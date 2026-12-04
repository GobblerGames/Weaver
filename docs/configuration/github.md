# GitHub webhooks

Create a release webhook for each repository:

1. Set the URL to `https://host/github/webhook` or the configured project path.
2. Use `application/json`.
3. Select release events.
4. Set a webhook secret matching the project or shared environment secret.
5. Test a published release.

The bot identifies projects by `repository.full_name`, validates signatures when test mode is disabled, and can ignore drafts or prereleases.
