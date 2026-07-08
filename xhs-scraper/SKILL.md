---
name: xhs-scraper
description: Use when a user needs Codex to install, configure, run, troubleshoot, or adapt the bundled Xiaohongshu/RED scraper for keyword note search, user search, note detail, comments, media download, and Feishu Base output.
---

# XHS Scraper

Version: `v0.1.4`

Use this skill to help users run the bundled Xiaohongshu scraper project safely and repeatably. The runnable project is in `assets/project/`; copy it to a user workspace before making runtime changes.

## Quick Workflow

1. Locate this skill folder and the project asset:
   - Skill root: the folder containing this `SKILL.md`
   - Project template: `assets/project`
2. Copy `assets/project` to a writable user workspace, then work inside that copy.
3. Read `references/setup.md` before first-time installation or distribution.
4. Read `references/configuration.md` before editing `.env`, Feishu settings, table schemas, or credentials.
5. Read `references/feishu-permissions.md` and run the Feishu preflight before any command that writes to Feishu.
6. Read `references/operations.md` before running scraping commands, diagnosing empty results, or changing scraper behavior.
7. Validate the skill/project packaging with `python scripts/verify_xhs_skill.py`.

## Safety Rules

- Never print, commit, or paste `XHS_COOKIE`, `cookies.json`, `FEISHU_APP_SECRET`, access tokens, or downloaded private media.
- Prefer a throwaway Xiaohongshu account. Warn users that high-frequency scraping can trigger verification or account restrictions.
- Do not run live scraping without user confirmation that they are allowed to collect the target data and use the configured account.
- Keep browser response interception as the default path. `core/sign.py` is intentionally a placeholder unless the project explicitly switches to pure API signing.

## Common Tasks

| User asks | Do this |
|---|---|
| "Install/setup this skill" | Read `references/setup.md`, copy `assets/project`, install dependencies, run `python main.py check`. |
| "Log in / cookie expired" | Use `python main.py login`; keep cookies local and ignored. |
| "Scrape keyword to Feishu" | Read configuration and `references/feishu-permissions.md`; run Feishu preflight first, then run `python main.py scrape-all -k "<keyword>" -n <count>`. |
| "Only search notes/users" | Use `python main.py search` or `python main.py search-user`; do not require Feishu config. |
| "Customize fields/tables" | Update dataclasses, scraper parse logic, table setup, and record mapping together. See `references/configuration.md`. |
| "Debug empty output" | Check login, keyword, browser visibility, `REQUEST_DELAY`, and response interception. See `references/operations.md`. |

## Bundled Resources

- `assets/project/` - runnable scraper project.
- `references/setup.md` - distribution, installation, and first-run flow.
- `references/configuration.md` - environment variables, Feishu fields, table sync, and secrets handling.
- `references/feishu-permissions.md` - required Feishu app scopes, user resource permissions, and preflight checks.
- `references/operations.md` - command reference, troubleshooting, and adaptation notes.
- `scripts/verify_xhs_skill.py` - offline packaging validation.

## Feishu Output Preference

For Codex distribution, prefer `FEISHU_AUTH_MODE=lark-cli`. This lets the project use the app/user identity already configured behind Codex via `lark-cli` to create or write Feishu Base data. Only ask users for `FEISHU_APP_ID` and `FEISHU_APP_SECRET` when they are running outside Codex or without `lark-cli`.
