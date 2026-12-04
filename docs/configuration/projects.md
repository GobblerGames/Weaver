# Project configuration

Minimal example:

```yaml
projects:
  example-game:
    display_name: Example Game
    github_owner: YourOrg
    github_repo: ExampleGame
    playtester_role_id: 123456789
    release_channel_id: 987654321
```

Defaults are inherited from `.env` for maintainer and webhook settings.

A project can be disabled without removing it:

```yaml
  archive:
    enabled: false
    github_repo: OldGame
    playtester_role_id: 111
    release_channel_id: 222
```
