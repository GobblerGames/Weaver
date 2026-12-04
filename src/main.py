import asyncio
import hashlib
import hmac

from aiohttp import web
from dotenv import load_dotenv

from .bot import WeaverBot
from .config import load_settings
from .database import Database

load_dotenv()


async def main() -> None:
    settings = load_settings()
    database = Database(settings.database_path)
    bot = WeaverBot(settings, database)

    async def github_webhook(request: web.Request) -> web.Response:
        body = await request.read()

        payload = await request.json()
        repository = payload.get("repository", {})
        full_name = repository.get("full_name")
        project = next(
            (
                item
                for item in settings.projects.values()
                if f"{item.github_owner}/{item.github_repo}".lower() == str(full_name).lower()
            ),
            None,
        )
        if project is None:
            return web.Response(status=202, text="Repository ignored")

        if not settings.github_test_mode:
            secret = project.webhook_secret
            if not secret:
                return web.Response(status=503, text="GitHub webhook secret is not configured")
            signature = request.headers.get("X-Hub-Signature-256", "")
            expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, expected):
                return web.Response(status=401, text="Invalid signature")

        event = request.headers.get("X-GitHub-Event")
        if event == "ping":
            return web.json_response({"status": "pong"})
        if event != "release":
            return web.Response(status=202, text="Event ignored")

        if payload.get("action") != "published":
            return web.Response(status=202, text="Release action ignored")

        release = payload["release"]
        if release.get("draft") and not project.include_draft:
            return web.Response(status=202, text="Draft release ignored")
        if release.get("prerelease") and not project.include_prerelease:
            return web.Response(status=202, text="Prerelease ignored")
        if project.dry_run:
            return web.json_response({"status": "dry-run", "project": project.id})

        if database.add_pending_release(project.id, release):
            if project.auto_publish:
                sent = await bot.publish_release(project, release)
                database.mark_release_status(project.id, str(release["id"]), "published")
            else:
                sent = await bot.prompt_for_release(project, release)
                if not sent:
                    database.mark_release_status(project.id, str(release["id"]), "dm_failed")

        return web.json_response({"status": "processed"})

    async def health(request: web.Request) -> web.Response:
        return web.json_response({"status": "ok", "discord_ready": bot.is_ready()})

    app = web.Application()
    app.router.add_post("/github/webhook", github_webhook)
    for project in settings.projects.values():
        if project.enabled and project.webhook_path not in ("", "/"):
            app.router.add_post(project.webhook_path, github_webhook)
    app.router.add_get("/health", health)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, settings.webhook_host, settings.webhook_port)
    await site.start()

    bot_task = asyncio.create_task(bot.start(settings.discord_token))
    try:
        await bot_task
    finally:
        await bot.close()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
