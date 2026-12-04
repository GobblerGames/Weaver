import httpx


class GitHubNotConfigured(RuntimeError):
    """Raised when GitHub integration is disabled or incomplete."""


class GitHubClient:
    def __init__(self, token: str, owner: str, repo: str):
        self.owner = owner
        self.repo = repo
        self.enabled = bool(token)
        self.headers = {
            "Authorization": f"Bearer {token}",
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
                headers=self.headers,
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
