# Codex Redbook Skill

Codex skill package for setting up and running the bundled Xiaohongshu/RED scraper.

## Install

Use the packaged zip:

```bash
unzip xhs-scraper-codex-skill.zip
mkdir -p ~/.codex/skills
cp -R xhs-scraper ~/.codex/skills/
```

Or copy the `xhs-scraper/` directory directly into `~/.codex/skills/`.

## Use

In Codex, ask:

```text
Use $xhs-scraper to set up and run Xiaohongshu scraping into Feishu Base.
```

The skill contains setup, configuration, operation, and troubleshooting references, plus a runnable scraper project under `xhs-scraper/assets/project/`.

## Verify

```bash
python xhs-scraper/scripts/verify_xhs_skill.py
```

Expected output:

```text
[OK] xhs-scraper skill package is valid
```
