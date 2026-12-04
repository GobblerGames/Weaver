# Weaver workspace

- Python 3.11+; use discord.py, aiohttp, httpx, SQLite.
- Secrets belong in `.env`, never in source or Docker images.
- Keep Discord and GitHub behavior modular under `src/`.
- Run `pytest` and `ruff check src tests` after changes.
