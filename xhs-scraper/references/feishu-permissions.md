# Feishu Permission Preflight

Before writing Xiaohongshu data to Feishu, Codex must verify permissions and stop early with a clear action list if anything is missing. Do not rely on users to discover required permissions by trial and error.

## Required Scopes

For `FEISHU_AUTH_MODE=lark-cli`, the Codex-backed Feishu app and the user authorization should include:

| Area | Required scopes | Why |
|---|---|---|
| Base file | `base:app:create`, `base:app:read`, `base:app:update` | Create or reuse the collection Base. |
| Tables | `base:table:read`, `base:table:create`, `base:table:delete` | List/create tables; Base creation may remove the default table. |
| Fields | `base:field:read`, `base:field:create` | Verify and add note/comment fields. |
| Records | `base:record:create`, `base:record:read`, `base:record:update` | Create rows and append attachment data. |
| Attachments | `drive:file:upload`, `drive:drive.metadata:readonly` | Upload cover, image, and video files into Base attachment fields. |
| User auth | `offline_access` | Keep user-mode `lark-cli` operations working across runs. |

`base:record:update` is included because attachment append flows mutate existing records after row creation.

## User Resource Permissions

Scopes are not enough. Also verify the current user can edit the target resource:

- If `FEISHU_APP_TOKEN` is set, the user must be able to edit that Base.
- If `FEISHU_APP_TOKEN` is empty and `FEISHU_FOLDER_TOKEN` is set, the user must be able to create files in that Drive folder.
- If media upload is enabled, the app/user must be allowed to upload Drive media.

## Preflight Steps

Run this before `python main.py scrape-all ...` when Feishu output is enabled:

```bash
python main.py feishu-check
```

This command performs the checks below and exits non-zero with a concrete action list if anything is missing.

Manual equivalent:

1. Check user auth:
   ```bash
   lark-cli auth status --json --verify
   ```
   Continue only if user identity is available and verified. If it is missing or expired, ask the user to run or complete `lark-cli auth login`.

2. Check app/user scopes:
   ```bash
   lark-cli auth scopes --json
   ```
   Compare the returned `userScopes` with the required scope list above. If any required scope is missing, stop and tell the user exactly which scope(s) to enable in the Feishu developer console and re-authorize.

3. If writing to an existing Base, verify access:
   ```bash
   lark-cli base +table-list --as user --base-token <FEISHU_APP_TOKEN> --limit 1 --json
   ```
   If this fails with permission or not found, stop and ask the user to grant edit access to the current user/app or provide a different Base token.

4. If creating a Base automatically, dry-run the create request:
   ```bash
   lark-cli base +base-create --as user --dry-run --name "<FEISHU_BASE_NAME>" --time-zone Asia/Shanghai
   ```
   If a folder token is configured, include `--folder-token <FEISHU_FOLDER_TOKEN>` and remind the user they need create permission in that folder.

5. Verify attachment upload capability with a dry-run when media is not skipped:
   ```bash
   lark-cli base +record-upload-attachment --as user --dry-run --base-token dummy_base --table-id tbl_dummy --record-id rec_dummy --field-id fld_dummy --file <relative-existing-file>
   ```
   Use a small relative file path that exists under the working directory. A dry-run should print the planned field check, media upload, and append-attachment requests. If the command itself is unavailable or scope errors mention Drive upload, stop and ask the user to enable `drive:file:upload`.

## User-Facing Failure Message

When preflight fails, report:

- The missing scope or failing resource check.
- Where to fix it: Feishu developer console app permissions, user re-authorization, Base sharing, or folder permission.
- The exact command to retry after fixing.

Do not start live Xiaohongshu scraping until Feishu preflight passes, unless the user explicitly chooses local summary output or sets `SKIP_MEDIA=true` for media-specific failures.
