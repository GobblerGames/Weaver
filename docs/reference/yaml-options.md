# YAML project options

## Identity

- `enabled`: Enable or disable the project.
- `display_name`: Human-readable name.
- `github_owner`, `github_repo`: GitHub repository.
- `guild_id`: Discord guild override.

## Discord access

- `playtester_role_ids`: Accepted playtester role IDs.
- `playtester_role_id`: Single-role shorthand.
- `allowed_reporter_role_ids`: Alternative or additional reporter roles.
- `admin_role_ids`: Administrative role IDs.
- `release_channel_id`: Changelog destination.
- `bug_channel_id`, `feature_channel_id`: Optional mirrored issue notifications.
- `audit_channel_id`: Optional audit log destination.

## GitHub

- `github_token_env`: Environment variable containing this project's token.
- `webhook_secret`: Project-specific webhook secret.
- `webhook_path`: Optional additional webhook endpoint.
- `bug_labels`, `feature_labels`: Issue labels.
- `bug_template`, `feature_template`: Template identifiers.
- `default_assignees`: GitHub usernames.
- `default_milestone`: GitHub milestone number.
- `issue_footer_template`: Footer format for issue bodies.

## Releases

- `maintainer_user_ids`: Multiple DM recipients.
- `maintainer_user_id`: Single maintainer shorthand.
- `release_mention_role_id`: Role mention for announcements.
- `release_embed_style`: Reserved presentation mode.
- `release_title_format`: Format with `{project_id}`, `{project_name}`, and `{version}`.
- `release_prefix`: Text inserted before the announcement.
- `changelog_required`: Require changelog text before publishing.
- `skip_allowed`: Allow maintainers to skip a prompt.
- `prompt_timeout`: DM view timeout in seconds.
- `prompt_retry`: Retry count for DM delivery.
- `include_prerelease`, `include_draft`: Accept prereleases and drafts.
- `auto_publish`: Publish GitHub release bodies without DM prompts.

## Commands and reports

- `report_cooldown`: Minimum seconds between submissions.
- `require_attachment`, `optional_attachment`: Attachment policy.
- `allowed_game_versions`: Accepted game versions.
- `max_open_reports_per_user`: Submission limit for open issues.
- `environment_tags`: Labels describing supported environments.

## Operations

- `timezone`, `log_level`, `metrics_enabled`.
- `dry_run`: Accept webhooks without publishing or prompting.
