import discord
import httpx
from discord import app_commands

from .auth import AuthNotConfigured, build_provider
from .config import Project
from .database import Database
from .github import GitHubClient, GitHubNotConfigured


class BugModal(discord.ui.Modal, title="Report a bug"):
    summary = discord.ui.TextInput(label="Bug summary", max_length=200)
    description = discord.ui.TextInput(label="What happened?", style=discord.TextStyle.paragraph, max_length=1000)
    reproduction = discord.ui.TextInput(
        label="Steps to reproduce", style=discord.TextStyle.paragraph, max_length=1000,
        required=False,
    )

    def __init__(self, github: GitHubClient, project: Project):
        super().__init__()
        self.github = github
        self.project = project
        self.reproduction.required = project.require_reproduction_steps

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        body = (
            "### Description\n" + str(self.description) + "\n\n"
            "### Steps to reproduce\n" + (str(self.reproduction) or "Not provided") + "\n\n"
            f"Reported by: {interaction.user.mention} (`{interaction.user.id}`)"
        )
        body += self.project.issue_footer_template.format(
            project=self.project.display_name,
            discord_user=str(interaction.user),
            discord_user_id=str(interaction.user.id),
        )
        try:
            issue = await self.github.create_issue(
                str(self.summary),
                body,
                list(self.project.bug_labels),
                list(self.project.default_assignees),
                self.project.default_milestone,
            )
        except (httpx.HTTPError, GitHubNotConfigured, AuthNotConfigured) as exc:
            await interaction.followup.send(f"Could not create the GitHub issue: {exc}", ephemeral=True)
            return
        await interaction.followup.send(f"Bug report created: {issue['html_url']}", ephemeral=True)


class FeatureModal(discord.ui.Modal, title="Request a feature"):
    summary = discord.ui.TextInput(label="Feature title", max_length=200)
    description = discord.ui.TextInput(
        label="What would you like to see?", style=discord.TextStyle.paragraph, max_length=1500
    )
    use_case = discord.ui.TextInput(
        label="Why is this useful?", style=discord.TextStyle.paragraph,
        max_length=1000, required=False,
    )

    def __init__(self, github: GitHubClient, project: Project):
        super().__init__()
        self.github = github
        self.project = project

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        body = (
            "### Feature description\n" + str(self.description) + "\n\n"
            "### Use case\n" + (str(self.use_case) or "Not provided") + "\n\n"
            f"Requested by: {interaction.user.mention} (`{interaction.user.id}`)"
        )
        body += self.project.issue_footer_template.format(
            project=self.project.display_name,
            discord_user=str(interaction.user),
            discord_user_id=str(interaction.user.id),
        )
        try:
            issue = await self.github.create_issue(
                str(self.summary),
                body,
                list(self.project.feature_labels),
                list(self.project.default_assignees),
                self.project.default_milestone,
            )
        except (httpx.HTTPError, GitHubNotConfigured, AuthNotConfigured) as exc:
            await interaction.followup.send(f"Could not create the GitHub issue: {exc}", ephemeral=True)
            return
        await interaction.followup.send(f"Feature request created: {issue['html_url']}", ephemeral=True)


class ChangelogModal(discord.ui.Modal, title="Write release changelog"):
    changelog = discord.ui.TextInput(
        label="Changelog", style=discord.TextStyle.paragraph, required=True, max_length=4000
    )

    def __init__(self, bot: "WeaverBot", project: Project, release_id: str, release_name: str, release_url: str):
        super().__init__()
        self.bot = bot
        self.project = project
        self.release_id = release_id
        self.release_name = release_name
        self.release_url = release_url

    async def on_submit(self, interaction: discord.Interaction) -> None:
        channel = self.bot.get_channel(self.project.release_channel_id)
        if channel is None:
            channel = await self.bot.fetch_channel(self.project.release_channel_id)
        title = self.project.release_title_format.format(project_id=self.project.id, project_name=self.project.display_name, version=self.release_name)
        mention = f"<@&{self.project.release_mention_role_id}> " if self.project.release_mention_role_id else ""
        content = f"{mention}{self.project.release_prefix}# {title}\n\n{self.changelog!s}\n\n[View on GitHub]({self.release_url})"
        await channel.send(content)
        self.bot.database.mark_release_status(self.project.id, self.release_id, "published")
        await interaction.response.send_message("Changelog published to Discord.", ephemeral=True)


class ReleasePromptView(discord.ui.View):
    def __init__(self, bot: "WeaverBot", project: Project, release: dict):
        super().__init__(timeout=project.prompt_timeout)
        self.bot = bot
        self.project = project
        self.release = release

    @discord.ui.button(label="Write changelog", style=discord.ButtonStyle.primary)
    async def write(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.send_modal(ChangelogModal(
            self.bot,
            self.project,
            str(self.release["id"]),
            self.release.get("name") or self.release["tag_name"],
            self.release["html_url"],
        ))

    @discord.ui.button(label="Skip", style=discord.ButtonStyle.secondary)
    async def skip(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if not self.project.skip_allowed:
            await interaction.response.send_message("Skipping is disabled for this project.", ephemeral=True)
            return
        self.bot.database.mark_release_status(self.project.id, str(self.release["id"]), "skipped")
        await interaction.response.send_message("Release prompt skipped.", ephemeral=True)


class WeaverBot(discord.Client):
    def __init__(self, settings, database: Database):
        intents = discord.Intents.default()
        super().__init__(intents=intents)
        self.settings = settings
        self.database = database
        self.github_clients = {
            project.id: GitHubClient(
                build_provider(project, settings),
                project.github_owner,
                project.github_repo,
            )
            for project in settings.projects.values()
            if project.enabled
        }
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        enabled_projects = [
            project
            for project in self.settings.projects.values()
            if project.enabled
        ]
        project_choices = [
            app_commands.Choice(name=project.display_name, value=project.id)
            for project in enabled_projects[:25]
        ]
        guild_ids = {project.guild_id for project in enabled_projects}

        for guild_id in guild_ids:
            guild = discord.Object(id=guild_id)

            @self.tree.command(
                name="report_bug",
                description="Report a bug for a game project",
                guild=guild,
            )
            @app_commands.describe(project="Game project")
            @app_commands.choices(project=project_choices)
            async def report_bug(interaction: discord.Interaction, project: str) -> None:
                selected = self.settings.projects.get(project)
                if selected is None or not selected.enabled:
                    await interaction.response.send_message("Unknown project.", ephemeral=True)
                    return
                if not self._is_playtester(interaction, selected):
                    await interaction.response.send_message(
                        f"You need a {selected.display_name} playtester role.", ephemeral=True
                    )
                    return
                await interaction.response.send_modal(BugModal(self.github_clients[selected.id], selected))

            @self.tree.command(
                name="report_feature",
                description="Request a feature for a game project",
                guild=guild,
            )
            @app_commands.describe(project="Game project")
            @app_commands.choices(project=project_choices)
            async def report_feature(interaction: discord.Interaction, project: str) -> None:
                selected = self.settings.projects.get(project)
                if selected is None or not selected.enabled:
                    await interaction.response.send_message("Unknown project.", ephemeral=True)
                    return
                if not self._is_playtester(interaction, selected):
                    await interaction.response.send_message(
                        f"You need a {selected.display_name} playtester role.", ephemeral=True
                    )
                    return
                await interaction.response.send_modal(FeatureModal(self.github_clients[selected.id], selected))

        for guild_id in guild_ids:
            await self.tree.sync(guild=discord.Object(id=guild_id))

    def _is_playtester(self, interaction: discord.Interaction, project: Project) -> bool:
        member = interaction.user
        if not isinstance(member, discord.Member):
            return False
        allowed = set(project.allowed_reporter_role_ids or project.playtester_role_ids)
        return any(role.id in allowed for role in member.roles)

    async def prompt_for_release(self, project: Project, release: dict) -> bool:
        name = release.get("name") or release["tag_name"]
        sent = False
        for user_id in project.maintainer_user_ids:
            for _attempt in range(project.prompt_retry):
                try:
                    user = await self.fetch_user(user_id)
                    dm = await user.create_dm()
                    await dm.send(
                        f"New {project.display_name} release published: **{name}**\n<{release['html_url']}>",
                        view=ReleasePromptView(self, project, release),
                    )
                    sent = True
                    break
                except discord.HTTPException:
                    continue
        return sent

    async def publish_release(self, project: Project, release: dict) -> bool:
        channel = self.get_channel(project.release_channel_id)
        if channel is None:
            channel = await self.fetch_channel(project.release_channel_id)
        title = project.release_title_format.format(
            project_id=project.id,
            project_name=project.display_name,
            version=release.get("name") or release["tag_name"],
        )
        mention = f"<@&{project.release_mention_role_id}> " if project.release_mention_role_id else ""
        body = release.get("body") or "No changelog was provided."
        await channel.send(
            f"{mention}{project.release_prefix}# {title}\n\n{body}\n\n[View on GitHub]({release['html_url']})"
        )
        return True
