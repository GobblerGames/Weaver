import os
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Project:
    id: str
    display_name: str
    enabled: bool
    github_owner: str
    github_repo: str
    guild_id: int
    playtester_role_ids: tuple[int, ...]
    release_channel_id: int
    maintainer_user_ids: tuple[int, ...]
    webhook_secret: str
    webhook_path: str
    github_token_env: str
    github_auth: str
    github_app_env_prefix: str
    bug_labels: tuple[str, ...]
    feature_labels: tuple[str, ...]
    bug_template: str
    feature_template: str
    default_assignees: tuple[str, ...]
    default_milestone: int | None
    release_mention_role_id: int | None
    release_embed_style: str
    release_title_format: str
    bug_channel_id: int | None
    feature_channel_id: int | None
    allowed_reporter_role_ids: tuple[int, ...]
    environment_tags: tuple[str, ...]
    bug_command_name: str
    feature_command_name: str
    require_reproduction_steps: bool
    issue_footer_template: str
    ephemeral_responses: bool
    report_cooldown: int
    require_attachment: bool
    optional_attachment: bool
    allowed_game_versions: tuple[str, ...]
    max_open_reports_per_user: int
    changelog_required: bool
    auto_publish: bool
    skip_allowed: bool
    prompt_timeout: int
    prompt_retry: int
    include_prerelease: bool
    include_draft: bool
    release_prefix: str
    timezone: str
    log_level: str
    metrics_enabled: bool
    admin_role_ids: tuple[int, ...]
    audit_channel_id: int | None
    dry_run: bool

    @property
    def playtester_role_id(self) -> int:
        return self.playtester_role_ids[0] if self.playtester_role_ids else 0

    @property
    def maintainer_user_id(self) -> int:
        return self.maintainer_user_ids[0] if self.maintainer_user_ids else 0


@dataclass(frozen=True)
class Settings:
    discord_token: str
    guild_id: int
    maintainer_user_id: int
    github_token: str
    github_owner: str
    webhook_secret: str
    github_test_mode: bool
    github_auth_mode: str
    config_path: str
    database_path: str
    webhook_host: str
    webhook_port: int
    projects: dict[str, Project]
    health_port: int


def required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def int_required(name: str) -> int:
    return int(required(name))


def load_project_registry(path: str, defaults: dict) -> dict[str, Project]:
    config_path = Path(path)
    if not config_path.is_file():
        raise RuntimeError(f"Project config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as config_file:
        data = yaml.safe_load(config_file) or {}

    raw_projects = data.get("projects")
    if not isinstance(raw_projects, dict) or not raw_projects:
        raise RuntimeError("config.yaml must define at least one project under 'projects'")

    projects: dict[str, Project] = {}
    for project_id, raw in raw_projects.items():
        if not isinstance(raw, dict):
            raise TypeError(f"Project '{project_id}' must be a YAML mapping")
        repository = str(raw.get("github_repo", ""))
        if not repository:
            raise RuntimeError(f"Project '{project_id}' is missing github_repo")

        github_auth = str(raw.get("github_auth", "")).lower()
        if github_auth not in ("", "token", "app"):
            raise ValueError(
                f"Project '{project_id}': github_auth must be 'token' or 'app', got '{github_auth}'"
            )

        projects[str(project_id)] = Project(
            id=str(project_id),
            display_name=str(raw.get("display_name", project_id)),
            enabled=bool(raw.get("enabled", True)),
            github_owner=str(raw.get("github_owner", defaults["github_owner"])),
            github_repo=repository,
            guild_id=int(raw.get("guild_id", defaults.get("guild_id", 0))),
            playtester_role_ids=tuple(int(x) for x in raw.get("playtester_role_ids", [raw.get("playtester_role_id", 0)])),
            release_channel_id=int(raw["release_channel_id"]),
            maintainer_user_ids=tuple(int(x) for x in raw.get("maintainer_user_ids", [raw.get("maintainer_user_id", defaults["maintainer_user_id"])])),
            webhook_secret=str(raw.get("webhook_secret", defaults["webhook_secret"])),
            webhook_path=str(raw.get("webhook_path", "/")),
            github_token_env=str(raw.get("github_token_env", "GITHUB_TOKEN")),
            github_auth=github_auth,
            github_app_env_prefix=str(raw.get("github_app_env_prefix", "")),
            bug_labels=tuple(raw.get("bug_labels", ["bug", "playtest"])),
            feature_labels=tuple(raw.get("feature_labels", ["enhancement", "playtest"])),
            bug_template=str(raw.get("bug_template", "")),
            feature_template=str(raw.get("feature_template", "")),
            default_assignees=tuple(raw.get("default_assignees", [])),
            default_milestone=int(raw.get("default_milestone", 0)) or None,
            release_mention_role_id=int(raw.get("release_mention_role_id", 0)) or None,
            release_embed_style=str(raw.get("release_embed_style", "default")),
            release_title_format=str(raw.get("release_title_format", "{project_id} - {version}")),
            bug_channel_id=int(raw.get("bug_channel_id", 0)) or None,
            feature_channel_id=int(raw.get("feature_channel_id", 0)) or None,
            allowed_reporter_role_ids=tuple(int(x) for x in raw.get("allowed_reporter_role_ids", [])),
            environment_tags=tuple(raw.get("environment_tags", [])),
            bug_command_name=str(raw.get("bug_command_name", "report_bug")),
            feature_command_name=str(raw.get("feature_command_name", "report_feature")),
            require_reproduction_steps=bool(raw.get("require_reproduction_steps", True)),
            issue_footer_template=str(raw.get("issue_footer_template", "")),
            ephemeral_responses=bool(raw.get("ephemeral_responses", False)),
            report_cooldown=int(raw.get("report_cooldown", 0)),
            require_attachment=bool(raw.get("require_attachment", False)),
            optional_attachment=bool(raw.get("optional_attachment", False)),
            allowed_game_versions=tuple(raw.get("allowed_game_versions", [])),
            max_open_reports_per_user=int(raw.get("max_open_reports_per_user", 5)),
            changelog_required=bool(raw.get("changelog_required", False)),
            auto_publish=bool(raw.get("auto_publish", False)),
            skip_allowed=bool(raw.get("skip_allowed", False)),
            prompt_timeout=int(raw.get("prompt_timeout", 300)),
            prompt_retry=int(raw.get("prompt_retry", 3)),
            include_prerelease=bool(raw.get("include_prerelease", False)),
            include_draft=bool(raw.get("include_draft", False)),
            release_prefix=str(raw.get("release_prefix", "")),
            timezone=str(raw.get("timezone", "UTC")),
            log_level=str(raw.get("log_level", "INFO")),
            metrics_enabled=bool(raw.get("metrics_enabled", False)),
            admin_role_ids=tuple(int(x) for x in raw.get("admin_role_ids", [])),
            audit_channel_id=int(raw.get("audit_channel_id", 0)) or None,
            dry_run=bool(raw.get("dry_run", False)),
        )
    return projects


def load_settings() -> Settings:
    maintainer_user_id = int_required("MAINTAINER_USER_ID")
    github_owner = os.getenv("GITHUB_REPO_OWNER", "YourOrg")
    webhook_secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    config_path = os.getenv("CONFIG_PATH", "./config.yaml")
    github_auth_mode = os.getenv("GITHUB_AUTH_MODE", "token").lower()
    if github_auth_mode not in ("token", "app"):
        raise RuntimeError("GITHUB_AUTH_MODE must be 'token' or 'app'")

    projects = load_project_registry(config_path, {
        "github_owner": github_owner,
        "maintainer_user_id": maintainer_user_id,
        "webhook_secret": webhook_secret,
        "guild_id": int_required("DISCORD_GUILD_ID"),
    })

    return Settings(
        discord_token=required("DISCORD_TOKEN"),
        guild_id=int_required("DISCORD_GUILD_ID"),
        maintainer_user_id=maintainer_user_id,
        github_token=os.getenv("GITHUB_TOKEN", ""),
        github_owner=github_owner,
        webhook_secret=webhook_secret,
        github_test_mode=os.getenv("GITHUB_TEST_MODE", "false").lower() in ("true", "1", "yes"),
        github_auth_mode=github_auth_mode,
        config_path=config_path,
        database_path=os.getenv("DATABASE_PATH", "/data/weaver.db"),
        webhook_host=os.getenv("WEBHOOK_HOST", "0.0.0.0"),
        webhook_port=int(os.getenv("WEBHOOK_PORT", "8080")),
        projects=projects,
        health_port=int(os.getenv("HEALTH_PORT", "8081")),
    )
