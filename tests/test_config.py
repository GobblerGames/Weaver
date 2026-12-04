from src.config import load_project_registry


def test_load_multiple_projects(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("""
projects:
  example-game:
    display_name: Example Game
    github_repo: ExampleGame
    playtester_role_id: 100
    release_channel_id: 200
  another:
    display_name: Another
    github_owner: DifferentOwner
    github_repo: AnotherGame
    playtester_role_id: 300
    release_channel_id: 400
""", encoding="utf-8")

    projects = load_project_registry(str(path), {
        "github_owner": "YourOrg",
        "maintainer_user_id": 999,
        "webhook_secret": "",
    })

    assert set(projects) == {"example-game", "another"}
    assert projects["example-game"].github_owner == "YourOrg"
    assert projects["another"].github_owner == "DifferentOwner"
    assert [project.display_name for project in projects.values()] == ["Example Game", "Another"]
