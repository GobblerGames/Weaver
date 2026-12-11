import pytest

from src.auth import (
    AuthNotConfigured,
    GitHubAppTokenProvider,
    StaticTokenProvider,
    build_provider,
)
from src.config import Settings


def _settings(github_auth_mode: str = "token", github_token: str = "") -> Settings:
    return Settings(
        discord_token="discord-token",
        guild_id=1,
        maintainer_user_id=1,
        github_token=github_token,
        github_owner="YourOrg",
        webhook_secret="",
        github_test_mode=False,
        github_auth_mode=github_auth_mode,
        config_path="./config.yaml",
        database_path="/tmp/weaver.db",
        webhook_host="0.0.0.0",
        webhook_port=8080,
        projects={},
        health_port=8081,
    )


def _project(**overrides) -> dict:
    base = {
        "id": "example-game",
        "display_name": "Example Game",
        "enabled": True,
        "github_owner": "YourOrg",
        "github_repo": "ExampleGame",
        "guild_id": 1,
        "playtester_role_ids": (100,),
        "release_channel_id": 200,
        "maintainer_user_ids": (1,),
        "webhook_secret": "",
        "webhook_path": "/",
        "github_token_env": "GITHUB_TOKEN",
        "github_auth": "",
        "github_app_env_prefix": "",
        "bug_labels": ("bug",),
        "feature_labels": ("enhancement",),
        "bug_template": "",
        "feature_template": "",
        "default_assignees": (),
        "default_milestone": None,
        "release_mention_role_id": None,
        "release_embed_style": "default",
        "release_title_format": "{project_id} - {version}",
        "bug_channel_id": None,
        "feature_channel_id": None,
        "allowed_reporter_role_ids": (),
        "environment_tags": (),
        "bug_command_name": "report_bug",
        "feature_command_name": "report_feature",
        "require_reproduction_steps": True,
        "issue_footer_template": "",
        "ephemeral_responses": False,
        "report_cooldown": 0,
        "require_attachment": False,
        "optional_attachment": False,
        "allowed_game_versions": (),
        "max_open_reports_per_user": 5,
        "changelog_required": False,
        "auto_publish": False,
        "skip_allowed": False,
        "prompt_timeout": 300,
        "prompt_retry": 3,
        "include_prerelease": False,
        "include_draft": False,
        "release_prefix": "",
        "timezone": "UTC",
        "log_level": "INFO",
        "metrics_enabled": False,
        "admin_role_ids": (),
        "audit_channel_id": None,
        "dry_run": False,
    }
    base.update(overrides)
    from src.config import Project

    return Project(**base)


async def test_static_provider_returns_token_and_enabled_state():
    assert await StaticTokenProvider("tok").token() == "tok"
    assert StaticTokenProvider("tok").enabled is True
    assert StaticTokenProvider("").enabled is False


async def test_build_provider_token_mode_uses_project_env(monkeypatch):
    monkeypatch.setenv("PROJECT_TOKEN", "project-token")
    provider = build_provider(_project(github_token_env="PROJECT_TOKEN"), _settings(github_token="global"))
    assert isinstance(provider, StaticTokenProvider)
    assert await provider.token() == "project-token"


async def test_build_provider_token_mode_falls_back_to_global(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    provider = build_provider(_project(), _settings(github_token="global-token"))
    assert await provider.token() == "global-token"


async def test_build_provider_app_mode_requires_credentials(monkeypatch):
    monkeypatch.delenv("GITHUB_APP_ID", raising=False)
    monkeypatch.delenv("GITHUB_PRIVATE_KEY", raising=False)
    with pytest.raises(AuthNotConfigured):
        build_provider(_project(github_auth="app"), _settings())


async def test_build_provider_app_mode_prefixed_credentials(monkeypatch):
    monkeypatch.setenv("P1_GITHUB_APP_ID", "123")
    monkeypatch.setenv("P1_GITHUB_PRIVATE_KEY", "key-material")
    monkeypatch.setenv("P1_GITHUB_INSTALLATION_ID", "456")
    provider = build_provider(
        _project(github_auth="app", github_app_env_prefix="P1_"),
        _settings(),
    )
    assert isinstance(provider, GitHubAppTokenProvider)
    assert provider.app_id == "123"
    assert provider.installation_id == 456
    assert provider.owner == "YourOrg"


async def test_app_provider_caches_token(monkeypatch):
    provider = GitHubAppTokenProvider("123", "key-material", installation_id=456, owner="YourOrg")
    calls = []

    async def fake_fetch():
        calls.append(1)
        return "installation-token", float(__import__("time").time() + 3600)

    monkeypatch.setattr(provider, "_fetch_installation_token", fake_fetch)

    assert await provider.token() == "installation-token"
    assert await provider.token() == "installation-token"
    assert len(calls) == 1


async def test_app_provider_refreshes_near_expiry(monkeypatch):
    import time

    provider = GitHubAppTokenProvider("123", "key-material", installation_id=456, owner="YourOrg")
    calls = []

    async def fake_fetch():
        calls.append(1)
        # Expiry inside the refresh margin forces a refresh on the next call.
        return "installation-token", time.time() + 60

    monkeypatch.setattr(provider, "_fetch_installation_token", fake_fetch)

    await provider.token()
    await provider.token()
    assert len(calls) == 2


async def test_app_provider_resolution_needs_owner():
    # _resolve_installation_id validates the owner before touching the client.
    provider = GitHubAppTokenProvider("123", "key-material", installation_id=None, owner=None)
    with pytest.raises(AuthNotConfigured):
        await provider._resolve_installation_id(None)
