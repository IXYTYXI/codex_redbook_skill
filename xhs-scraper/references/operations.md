# Operations and Troubleshooting

## Commands

Run inside the copied project.

```bash
python main.py check
python main.py login
python main.py search "美食" -n 20
python main.py search-user "美食博主" -n 10
python main.py note <note_id> <xsec_token>
python main.py comment <note_id> <xsec_token> -n 50
python main.py user <user_id> --notes -n 30
python main.py scrape-all -k "美食" -n 20
```

## Recommended Full Pipeline

1. `python main.py check`
2. `python main.py login`
3. `python main.py search "<keyword>" -n 3`
4. Confirm Feishu output mode. In Codex, keep `FEISHU_AUTH_MODE=lark-cli`; set `FEISHU_APP_TOKEN` only when writing to an existing Base.
5. Read `references/feishu-permissions.md` and run `python main.py feishu-check`. Stop and ask the user to open missing scopes, re-authorize, or grant Base/folder edit access if any check fails.
6. `python main.py scrape-all -k "<keyword>" -n <count>`

Use small counts first. Increase gradually after login, table creation, and Base writes are verified.

## How It Works

The scraper uses Playwright browser response interception. Xiaohongshu's own page signs requests; the scraper captures responses and parses them. Keep this route unless there is a clear reason to build pure API signing.

Important flow details:

- Search results provide per-note `xsec_token`.
- Detail pages use SSR `window.__INITIAL_STATE__`, with API and DOM fallbacks.
- Comments include first-level comments and optional sub-comments.
- Media downloads to `downloads/`. In `lark-cli` mode, records are created first, then cover/image/video files are uploaded into Base attachment fields. In `app-secret` mode, files are uploaded to Drive media first and written by file token.

## Empty Results

Check in this order:

1. Login: rerun `python main.py login`.
2. Browser mode: use headed mode (`XHS_HEADLESS=false`).
3. Keyword: test a common keyword with `-n 3`.
4. Delay: keep `REQUEST_DELAY` at `3` or higher.
5. Account risk controls: wait, switch account, or reduce volume.
6. Page/API changes: inspect `scrapers/keyword.py` response interception patterns.

## Login Failures

The project should fail fast when login is missing. If a user is on a server without a display:

1. Log in on a desktop machine.
2. Copy `cookies.json` into the project copy.
3. Set `XHS_HEADLESS=true`.
4. Run `python main.py search "<keyword>" -n 3`.

## Feishu Write Failures

Common causes:

- `lark-cli` is not installed or not authenticated
- Current `lark-cli` identity cannot access the target Base or folder
- App ID/secret mismatch when using legacy `FEISHU_AUTH_MODE=app-secret`
- App not authorized for Base in legacy app-secret mode
- Missing Drive/media scopes for attachments
- Existing table has incompatible field types
- Upload file too large or URL blocked

For old tables with wrong field types, create a new Base/table rather than trying to mutate field types in place.

In Codex distribution, prefer this recovery order:

1. Run `lark-cli auth status --json --verify`.
2. If using an existing Base, confirm `FEISHU_APP_TOKEN` is a Base token and the current user/app can edit it.
3. If creating a new Base, confirm `FEISHU_FOLDER_TOKEN` is empty or points to a folder the current user/app can write to.
4. If `lark-cli` auth is impossible, switch to `FEISHU_AUTH_MODE=app-secret` and fill legacy credentials locally.

## Live Scraping Safety

- Confirm the user wants to run live scraping before opening browser windows or collecting data.
- Keep counts small for tests.
- Do not expose cookies, app secrets, tokens, or downloaded media in chat.
- Prefer lark-cli Base output in Codex. Use local summary only when Base writing is intentionally disabled or unavailable.
