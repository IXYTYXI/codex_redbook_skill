# Configuration Reference

## Environment Variables

Create `.env` from `.env.example` inside the copied project.

| Variable | Required | Notes |
|---|---|---|
| `XHS_COOKIE` | login alternative | Prefer `python main.py login`; never paste this in chat or commits. |
| `XHS_KEYWORD` | optional | Default keyword for `scrape-all` when `-k` is omitted. |
| `FEISHU_APP_ID` | Feishu output | Feishu self-built app ID. |
| `FEISHU_APP_SECRET` | Feishu output | Secret; never print or commit. |
| `FEISHU_APP_TOKEN` | Feishu output | Base app token. Empty means local summary only. |
| `NOTE_TABLE_ID` | optional | Reuse a specific note table. Empty means find/create by name. |
| `USER_TABLE_ID` | optional | Reserved for user table workflows. |
| `COMMENT_TABLE_ID` | optional | Reuse a specific comment table. Empty means find/create by name when comments are enabled. |
| `REQUEST_DELAY` | optional | Default `3`. Keep conservative to reduce risk controls. |
| `MAX_PAGES` | optional | Search/list pagination cap. |
| `MAX_NOTES` | optional | Default `scrape-all` note count. |
| `MAX_COMMENTS_PER_NOTE` | optional | First-level comments per note. |
| `MAX_SUB_COMMENTS_PER` | optional | Replies per first-level comment. |
| `SKIP_DETAIL` | optional | `true` skips detail enrichment. |
| `SKIP_COMMENTS` | optional | `true` skips comments and comment table creation. |
| `SKIP_MEDIA` | optional | `true` skips media download/upload. |
| `XHS_HEADLESS` | optional | Default `false`; headed is more reliable for login and risk controls. |
| `PROXY_URL` | optional | Playwright proxy server URL. |

## Feishu Requirements

The Feishu app needs access to the target Base:

- Bitable/Base read-write permission
- Drive/media upload permission if using attachments
- The app must be added to or authorized for the target Base/folder as required by the tenant

The scraper can create or reuse two tables:

- `小红书笔记`
- `小红书评论`

When reusing an existing table, `storage/feishu.py` checks current fields and adds missing fields before writing.

## Field Schema

Note fields include:

- `笔记ID`, `作者`, `作者ID`, `标题`, `正文`
- `笔记链接`, `封面`, `图片`, `视频`
- `类型`, `点赞数`, `收藏数`, `评论数`, `分享数`
- `发布时间`, `话题标签`, `搜索关键词`, `爬取时间`
- `封面附件`, `视频附件`, `图片附件`

Comment fields include:

- `评论ID`, `笔记ID`, `父评论ID`
- `回复对象`, `回复对象ID`
- `评论内容`, `用户昵称`, `用户ID`
- `点赞数`, `回复数`, `发布时间`
- `搜索关键词`, `爬取时间`

## Adding New Fields

Change all affected layers together:

1. `models/data.py` dataclass
2. The scraper parser that extracts the value
3. `storage/feishu.py` table setup fields
4. `storage/feishu.py` record mapping
5. Any command output or documentation that should expose the value

Run `python main.py check` after editing.
