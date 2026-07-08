# Setup and Distribution

Current skill version: `v0.1.4`

## Package Layout

This Codex skill is self-contained:

```text
xhs-scraper/
├── SKILL.md
├── agents/openai.yaml
├── assets/project/        # runnable scraper template
├── references/
└── scripts/
```

Distribute the whole `xhs-scraper` folder. Users can install it by copying the folder into their Codex skills directory, commonly `~/.codex/skills/`.

## First-Time Project Copy

Do not run the scraper directly from `assets/project` when helping a user long-term. Copy it to a normal workspace first so runtime files stay outside the skill package:

```bash
cp -R /path/to/xhs-scraper/assets/project ./xhs-scraper-project
cd ./xhs-scraper-project
```

Runtime files that must remain local and unshared:

- `.env`
- `cookies.json`
- `xhs-cookies.json`
- `downloads/`

## Install Dependencies

Run inside the copied project:

```bash
python -m pip install -r requirements.txt
python -m playwright install chromium
python main.py check
```

`python main.py check` is offline and should print `xhs-scraper scaffold OK`.

If dependency installation fails due to network restrictions, ask the user before retrying with network access or a package mirror.

## Feishu Setup in Codex

The distributed default is:

```bash
FEISHU_AUTH_MODE=lark-cli
FEISHU_LARKCLI_AS=user
```

With this mode, the scraper uses the `lark-cli` app/user identity already configured behind Codex. Users do not need to copy app secrets into `.env`.

To write into an existing Base, set:

```bash
FEISHU_APP_TOKEN=<base_token>
```

To let Codex create a Base automatically, leave `FEISHU_APP_TOKEN` empty and optionally set:

```bash
FEISHU_BASE_NAME=小红书采集数据
FEISHU_FOLDER_TOKEN=<drive_folder_token>
```

Use `FEISHU_AUTH_MODE=app-secret` only for non-Codex environments that cannot call `lark-cli`.

## Login

Run:

```bash
python main.py login
```

A visible browser opens. The user logs into Xiaohongshu by QR code or phone. Successful login writes local `cookies.json` and mirrors `XHS_COOKIE` into `.env`.

For headless servers, log in on a desktop runtime first, then copy `cookies.json` to the server-side project copy. Set `XHS_HEADLESS=true` only after a valid session exists.

## Distribution Checklist

Before sharing the skill package:

```bash
python scripts/verify_xhs_skill.py
```

Also check that no runtime secrets were copied:

- no `.env` inside `assets/project`
- no `cookies.json`
- no `downloads/`
- no `__pycache__/` or `*.pyc`
