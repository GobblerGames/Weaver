import httpx


class GitHubNotConfigured(RuntimeError):
    """Raised when GitHub integration is disabled or incomplete."""


class GitHubClient:
    def __init__(self, provider, owner: str, repo: str):
        """``provider`` is a token provider from :mod:`src.auth` (a plain
        token string is accepted for convenience and wrapped statically)."""
        from .auth import StaticTokenProvider

        if isinstance(provider, str):
            provider = StaticTokenProvider(provider)
        self.owner = owner
        self.repo = repo
        self.provider = provider
        self.enabled = provider.enabled

    async def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {await self.provider.token()}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    async def create_issue(
        self,
        title: str,
        body: str,
        labels: list[str],
        assignees: list[str] | None = None,
        milestone: int | None = None,
    ) -> dict:
        if not self.enabled:
            raise GitHubNotConfigured("GitHub integration is not configured.")
        url = f"https://api.github.com/repos/{self.owner}/{self.repo}/issues"
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                url,
                headers=await self._headers(),
                json={
                    "title": title,
                    "body": body,
                    "labels": labels,
                    "assignees": assignees,
                    "milestone": milestone,
                },
            )
            response.raise_for_status()
            return response.json()
