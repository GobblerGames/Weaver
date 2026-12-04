# GameDev Discord Bot

A configurable Discord bot that connects game repositories, playtesters, and maintainers.

The bot supports multiple projects in one Discord server, each with its own GitHub repository, playtester role, release channel, maintainers, issue labels, and webhook settings.

## Quick start

1. Copy `.env.example` to `.env`.
2. Create or edit `config.yaml`.
3. Add `GITHUB_TOKEN`, Discord IDs, and webhook secrets.
4. Run `docker compose up --build -d`.

See the Docker deployment guide for the shortest working setup.
