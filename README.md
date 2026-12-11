# Weaver

A self-hosted, configurable Discord and GitHub integration bot for connecting playtesters with game studios across multiple projects.

## Minimal deployment

1. Copy `.env.example` to `.env`.
2. Set `DISCORD_TOKEN`, `DISCORD_GUILD_ID`, `MAINTAINER_USER_ID`, `GITHUB_TOKEN`, and `GITHUB_WEBHOOK_SECRET`.
3. Configure `config.yaml`:

```yaml
projects:
  example-game:
    display_name: Example Game
    github_owner: YourOrg
    github_repo: ExampleGame
    playtester_role_id: 123456789
    release_channel_id: 987654321
```

4. Start with Docker:

```sh
docker compose up --build -d
```

## GitHub authentication

The default static-token setup is the minimal self-hosted path (one env var). To
use a GitHub App with short-lived installation tokens instead, see
[`docs/authentication.md`](docs/authentication.md).

## Documentation

Detailed configuration, commands, webhooks, YAML options, and deployment guides are in [`docs/`](docs/).

To preview the GitHub Pages documentation locally:

```sh
pip install mkdocs mkdocs-material
mkdocs serve
```

## Development

```sh
pytest
ruff check src tests
```
