# Environment configuration

Secrets belong in `.env` and must not be committed.

```dotenv
DISCORD_TOKEN=
DISCORD_GUILD_ID=
MAINTAINER_USER_ID=
GITHUB_TOKEN=
GITHUB_REPO_OWNER=YourOrg
GITHUB_WEBHOOK_SECRET=
GITHUB_TEST_MODE=false
CONFIG_PATH=./config.yaml
DATABASE_PATH=/data/weaver.db
WEBHOOK_HOST=0.0.0.0
WEBHOOK_PORT=8080
HEALTH_PORT=8081
LOG_LEVEL=INFO
TIMEZONE=UTC
```

Project entries can override maintainer, owner, webhook secret, guild, and token variables.
