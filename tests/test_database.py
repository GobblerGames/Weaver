from src.database import Database


def test_release_is_only_added_once(tmp_path):
    database = Database(str(tmp_path / "test.db"))
    release = {
        "id": 123,
        "tag_name": "v1.0.0",
        "name": "Example Game 1.0",
        "html_url": "https://github.com/YourOrg/ExampleGame/releases/tag/v1.0.0",
        "body": "Initial release",
    }

    assert database.add_pending_release("example-game", release) is True
    assert database.add_pending_release("example-game", release) is False
    assert database.add_pending_release("other-game", release) is True


def test_mark_release_status(tmp_path):
    database = Database(str(tmp_path / "test.db"))
    database.add_pending_release("example-game", {
        "id": 321,
        "tag_name": "v1.1.0",
        "name": "Example Game 1.1",
        "html_url": "https://github.com/YourOrg/ExampleGame/releases/tag/v1.1.0",
        "body": "",
    })
    database.mark_release_status("example-game", "321", "skipped")
