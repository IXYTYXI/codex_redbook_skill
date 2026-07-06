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
4. Configure Feishu only after search works.
5. `python main.py scrape-all -k "<keyword>" -n <count>`

Use small counts first. Increase gradually after login, table creation, and media upload are verified.

## How It Works

The scraper uses Playwright browser response interception. Xiaohongshu's own page signs requests; the scraper captures responses and parses them. Keep this route unless there is a clear reason to build pure API signing.

Important flow details:

- Search results provide per-note `xsec_token`.
- Detail pages use SSR `window.__INITIAL_STATE__`, with API and DOM fallbacks.
- Comments include first-level comments and optional sub-comments.
- Media downloads to `downloads/`, uploads to Feishu, then temporary files are cleaned.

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

- App ID/secret mismatch
- App not authorized for Base
- Missing Drive/media scopes for attachments
- Existing table has incompatible field types
- Upload file too large or URL blocked

For old tables with wrong field types, create a new Base/table rather than trying to mutate field types in place.

## Live Scraping Safety

- Confirm the user wants to run live scraping before opening browser windows or collecting data.
- Keep counts small for tests.
- Do not expose cookies, app secrets, tokens, or downloaded media in chat.
- Prefer local summary mode when Feishu credentials are not configured.
