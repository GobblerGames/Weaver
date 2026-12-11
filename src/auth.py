"""Token providers for GitHub authentication.

Self-hosting stays the first-class setup: the default provider reads a static
token (a PAT or CI-style token) from the environment, exactly one env var and
no other infrastructure. GitHub App mode is opt-in and mints short-lived
installation tokens locally, so a self-hosted instance never depends on any
hosted Weaver service or on credentials it does not own.
"""

import os
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import jwt

from .config import Project, Settings


class AuthNotConfigured(RuntimeError):
    """Raised when the selected auth mode is incomplete or misconfigured."""


class StaticTokenProvider:
    """Returns a fixed token read from the environment (the default mode)."""

    def __init__(self, token: str):
        self.token_value = token or ""

    @property
    def enabled(self) -> bool:
        return bool(self.token_value)

    async def token(self) -> str:
        return self.token_value


INSTALLATION_TOKEN_REFRESH_MARGIN = 300  # refresh 5 minutes before expiry


class GitHubAppTokenProvider:
    """Mints and caches short-lived GitHub App installation tokens.

    Credentials come from the instance's own environment: an App ID, the PEM
    private key of an App the instance owner controls, and optionally a pinned
    installation ID. When no installation ID is given, the installation is
    resolved for the project owner, which is what lets one instance serve
    several repositories or teams without sharing credentials with them.
    """

    def __init__(
        self,
        app_id: str,
        private_key: str,
        installation_id: int | None = None,
        owner: str | None = None,
    ):
        self.app_id = app_id
        self.private_key = private_key
        self.installation_id = installation_id
        self.owner = owner
        self._token: str | None = None
        self._expires_at = 0.0

    @property
    def enabled(self) -> bool:
        return bool(self.app_id and self.private_key)

    def _mint_jwt(self) -> str:
        now = int(time.time())
        return jwt.encode(
            {"iat": now - 60, "exp": now + 540, "iss": self.app_id},
            self.private_key,
            algorithm="RS256",
        )

    def _headers(self, with_jwt: bool = False) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if with_jwt:
            headers["Authorization"] = f"Bearer {self._mint_jwt()}"
        return headers

    async def _resolve_installation_id(self, client: httpx.AsyncClient) -> int:
        if not self.owner:
            raise AuthNotConfigured(
                "GITHUB_INSTALLATION_ID is required when the project owner is unknown."
            )
        for prefix in ("orgs", "users"):
            response = await client.get(
                f"https://api.github.com/{prefix}/{self.owner}/installation",
                headers=self._headers(with_jwt=True),
            )
            if response.status_code == 200:
                return int(response.json()["id"])
        raise AuthNotConfigured(
            f"No GitHub App installation found for owner '{self.owner}'. "
            "Install the App on the target repository first."
        )

    async def _fetch_installation_token(self) -> tuple[str, float]:
        async with httpx.AsyncClient(timeout=20) as client:
            installation_id = self.installation_id or await self._resolve_installation_id(client)
            response = await client.post(
                f"https://api.github.com/app/installations/{installation_id}/access_tokens",
                headers=self._headers(with_jwt=True),
            )
            response.raise_for_status()
            data = response.json()
        expires_at = datetime.fromisoformat(data["expires_at"].replace("Z", "+00:00"))
        return data["token"], expires_at.timestamp()

    async def token(self) -> str:
        now = time.time()
        if self._token is not None and now < self._expires_at - INSTALLATION_TOKEN_REFRESH_MARGIN:
            return self._token
        token, expires_at = await self._fetch_installation_token()
        self._token = token
        self._expires_at = expires_at
        return token


def build_provider(project: Project, settings: Settings):
    """Build the token provider for a project from its config and the environment.

    Mode resolution: per-project ``github_auth`` override first, then the global
    ``GITHUB_AUTH_MODE`` (default ``token``). Static-token mode keeps reading the
    per-project ``github_token_env`` variable, falling back to the global token.
    """
    mode = (project.github_auth or settings.github_auth_mode or "token").lower()
    if mode == "app":
        prefix = project.github_app_env_prefix or ""
        app_id = os.getenv(prefix + "GITHUB_APP_ID", "")
        private_key = os.getenv(prefix + "GITHUB_PRIVATE_KEY", "")
        key_path = os.getenv(prefix + "GITHUB_PRIVATE_KEY_PATH", "")
        if not private_key and key_path:
            private_key = Path(key_path).read_text(encoding="utf-8")
        installation = os.getenv(prefix + "GITHUB_INSTALLATION_ID", "")
        provider = GitHubAppTokenProvider(
            app_id=app_id,
            private_key=private_key,
            installation_id=int(installation) if installation else None,
            owner=project.github_owner,
        )
        if not provider.enabled:
            raise AuthNotConfigured(
                f"Project '{project.id}' uses GitHub App auth but "
                f"'{prefix}GITHUB_APP_ID' / private key are not configured."
            )
        return provider
    return StaticTokenProvider(os.getenv(project.github_token_env, settings.github_token))
