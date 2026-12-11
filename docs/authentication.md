# GitHub authentication

Weaver supports two authentication modes for its GitHub API calls. The default
keeps self-hosting as simple as possible; the GitHub App mode is opt-in.

## Static token (default)

The simplest setup, and the recommended starting point for a self-hosted
instance: one environment variable.

1. Create a fine-grained personal access token scoped to the repository, with
   **Issues: read and write** (and **Contents: read** if you use the release
   changelog features).
2. Set it in `.env`:

```sh
GITHUB_TOKEN=github_pat_...
```

Per-project overrides still work: set `github_token_env` on a project in
`config.yaml` to read the token from a different variable, so one instance can
talk to repositories owned by different accounts or organizations.

## GitHub App (opt-in)

GitHub App authentication uses short-lived installation tokens that the
instance mints locally from credentials it owns. Nothing is shared with any
hosted service, and the instance keeps working offline from GitHub's
perspective between token refreshes.

Create a GitHub App that **you** control (an organization-owned App with zero
code is fine), install it on the target repositories, and configure:

```sh
GITHUB_AUTH_MODE=app
GITHUB_APP_ID=123456
GITHUB_PRIVATE_KEY_PATH=/run/secrets/weaver-app.pem
# Optional: resolve the installation automatically per project owner if unset.
GITHUB_INSTALLATION_ID=789012
```

Recommended App permissions, nothing more:

* **Issues: read and write**
* **Contents: read** (release changelog features)

Notes:

* `GITHUB_PRIVATE_KEY` (inline PEM) can be used instead of
  `GITHUB_PRIVATE_KEY_PATH` when the key cannot be mounted as a file.
* If `GITHUB_INSTALLATION_ID` is unset, Weaver resolves the installation for
  each project's `github_owner` (organization first, then user account). This
  is what allows one instance to serve repositories from several owners without
  pinning IDs. Only the App owner can mint installation tokens, so each
  self-hosted instance must use an App it controls; a single shared App cannot
  be distributed to other self-hosters.
* Installation tokens are cached and refreshed about five minutes before they
  expire.

## Per-project GitHub App credentials

A project can override the global mode and credential names, which lets one
instance mix modes across projects:

```yaml
projects:
  example-game:
    github_auth: app
    github_app_env_prefix: P1_
```

With the prefix above, Weaver reads `P1_GITHUB_APP_ID`,
`P1_GITHUB_PRIVATE_KEY` / `P1_GITHUB_PRIVATE_KEY_PATH`, and
`P1_GITHUB_INSTALLATION_ID` for that project.
