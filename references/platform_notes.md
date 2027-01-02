# 平台与排障说明

支持平台：B站（视频、专栏 / 图文动态、UP 主投稿 / 合集 / 系列 / 总览等聚合链接）、小红书（图文笔记 / 视频笔记）与雪球（图文帖）。其他平台的链接会被 `download.py` 拒绝（`不支持的链接`）。

## B站（bilibili.com）

### 访问限制
- 1080P 及以上清晰度需要登录；总结场景一般 720P 足够（`--max-height 720`）。
- 部分视频有地区限制，连续请求可能触发风控。

### 字幕类型
- **人工字幕**：UP 主或官方添加，质量最高。
- **AI 字幕**：B站自动生成（中文）。
- **弹幕不是字幕**：脚本用 `--sub-langs all,-danmaku` 排除。

### Cookies

方式 1，从浏览器读取（推荐）：

```bash
python scripts/download.py --url "URL" --output "$WORK" --cookies-from-browser chrome
```

支持 chrome、edge、firefox、brave、opera、vivaldi（以 yt-dlp 当前版本为准）。
若浏览器正在运行导致 cookies 数据库被锁定而读取失败，先关闭浏览器再试。

方式 2，手动导出：

1. 浏览器登录 B站，用「Get cookies.txt」类扩展导出。
2. 存到任意安全位置（例如 `<技能目录>/assets/cookies/bilibili.txt`，该目录已被 `.gitignore` 忽略），不要把 cookies 提交到版本库。
3. 调用时加 `--cookies "<cookies 文件的绝对路径>"`。

方式 3，用 `scripts/login_check.py` 一次导入并验证（配合扩展导出的 cookies.txt / JSON）：

```bash
python scripts/login_check.py --cookies "C:/path/bilibili-cookies.txt" --test-space 517327498 --compare-anonymous
```

- 支持 Netscape `cookies.txt`、扩展导出的 JSON（EditThisCookie / Cookie-Editor）和 Cookie 头文本；只保留 `bilibili.com` 域，规范化保存到 `<技能目录>/assets/cookies/bilibili.txt`（`--save` 可改、`--no-save` 关闭）；不带任何 cookie 参数时默认读取该文件。
- 先调 `x/web-interface/nav` 报告 `isLogin / uname / mid`，再实测投稿列表接口（`--test-space` 支持 mid 或空间链接，默认只取第 1 页以免多请求触发风控；`--compare-anonymous` 同时测匿名做对比）；输出 JSON 只列 cookie 字段名，不含值；退出码 0 = 登录态有效且（若要求）实测通过。
- **为什么不用 `--cookies-from-browser`**：Windows 上 Chrome / Edge 运行时独占锁定 cookies 数据库（yt-dlp 报 `Could not copy Chrome cookie database`）；即使读到库，新版 Chrome / Edge 的 cookies 是 v20 应用绑定加密，yt-dlp 报 `Failed to decrypt with DPAPI`（yt-dlp issue #10927）。这两种情况都改用扩展导出 cookies.txt 再走方式 3；Firefox 等未用应用绑定加密的浏览器仍可直接 `--cookies-from-browser`。

方式 4，全自动（推荐）：`login_check.py --login` 用 Playwright 驱动**系统已装 Edge / Chrome 的独立资料目录**，不碰日常浏览器的 cookies 数据库，也不受锁库 / v20 加密影响：

```bash
python scripts/login_check.py --login --test-space 517327498 --compare-anonymous
```

- 首次运行：资料目录（`<技能目录>/assets/cookies/browser-profile/`，已被 `.gitignore` 忽略）里没有有效登录态时，会弹出浏览器窗口打开 B站登录页，用 B站 App 扫码（或账号密码）登录一次；脚本检测到有效 `SESSDATA` 后自动导出全部 `bilibili.com` cookies → 规范化保存到 `assets/cookies/bilibili.txt` → 跑 nav 校验与投稿接口实测 → 关闭窗口。
- 之后：登录态有效时 `--login` 先无头复用资料目录直接导出（不弹窗）；只有登录过期才再次弹窗。`--login-timeout` 调等待秒数（默认 300），`--profile` 换资料目录。
- 依赖：`pip install playwright`（只用系统浏览器 channel，无需 `playwright install` 下载浏览器）；未安装时其余三种方式（文件 / Cookie 头 / `--cookies-from-browser`）不受影响，脚本仍只用标准库。
- 实测（2026-12-31，本机代理出口）：首次 `--login` 弹出 Edge 窗口，扫码后约 33 秒完成导出 + 保存 + nav 校验 + 投稿接口实测并自动关窗；之后 `--login` 无头复用资料目录约 6 秒完成、不弹窗（`browser_login.reused=true`）。

### 图文（专栏 / 图文动态，bili_note.py）

`download.py` 识别下列链接后调用 `scripts/bili_note.py`（纯标准库），抓正文 + 图片，不走 yt-dlp：

| 链接 | 处理 |
|---|---|
| `bilibili.com/read/cv<数字>`、`read/mobile?id=<数字>` | 读取页面 `__INITIAL_STATE__.detail`；页面被服务端切到旧版空壳（无状态、落到 `/read/cv<id>/`）时回退 `x/article/view?id=<cv>`（`data.opus.content.paragraphs` 与页面同构） |
| `bilibili.com/opus/<数字>`、`m.bilibili.com/opus/<数字>`、`t.bilibili.com/<数字>` | 读取 opus 页面 `__INITIAL_STATE__.detail`（`t.bilibili.com` 先规范成 `www.bilibili.com/opus/<id>`） |
| `b23.tv/<短码>` | 先跟随跳转判断：指向图文 / 动态走 bili_note，指向视频仍交给 yt-dlp，指向聚合链接给出展开提示 |

- 页面 `modules` 解析：`MODULE_TYPE_AUTHOR`（`name` / `mid` / `pub_ts` / `pub_time`）、`MODULE_TYPE_TITLE`、`MODULE_TYPE_TOPIC`、`MODULE_TYPE_TOP`（`display.album.pics` 封面）、`MODULE_TYPE_CONTENT`（`paragraphs`：`para_type=1` 文本节点 `word.words` / `rich.text`，`para_type=2` 图片 `pic.pics`，其他段落类型尽量提取可见文本）、`MODULE_TYPE_STAT`、`MODULE_TYPE_COPYRIGHT`。
- 笔记 ID：带 `cv` 编号（`read/cv`，或 opus 页 `basic.article_type=4` 且 `rid_str` 为数字 / 版权 `right_text=cv<id>`）→ `cv<id>`；否则 `opus<opus_id>`。图片列表 = 顶部封面 + 正文配图（按 URL 去重，`http://` 统一成 `https://`），按原顺序保存到 `images/01.jpg…`。
- 输出 JSON：`content_type`（`article` / `opus`）、`note_type`（`image` / `text`）、`char_count`、`image_count`、`image_files`、`failed_images`、`warnings`；`<笔记ID>.info.json` 字段与 yt-dlp / 小红书 info.json 兼容（`description` 为纯文本正文，`uploader` 为作者名，`upload_date` 为发布日期）。
- 风控：opus 页面与专栏页面通常匿名可读；`x/article/view` 在机房 / 代理 IP 上可能返回 `-352`（风控校验失败）。遇到 `-352` 不要连续重试：用 `--cookies assets/cookies/bilibili.txt`（或 `--cookie "SESSDATA=..."`）重试；`login_check.py --login` 可扫码导出。请求 `--audio` / `--video` 会明确报错「B站图文没有音频/视频」。
- 图文不需要字幕、转写与抽帧，直接进入写作步骤。

### UP 主投稿 / 合集 / 系列 / 总览（expand_links.py）

`download.py` 只处理单个视频；UP 主空间、合集、系列链接先用 `scripts/expand_links.py` 展开成视频列表（纯标准库，JSON 输出），再用 `videos[].url` 逐个走后续流程（单个视频用 `download.py`，整批用下方 `batch_prepare.py` 并发准备）：

```bash
python scripts/expand_links.py --url "https://space.bilibili.com/<mid>/lists/<id>?type=season" --order asc
```

| 链接形态 | kind | 用到的接口 |
|---|---|---|
| `space.bilibili.com/<mid>`、`/video`、`/upload/video` | `space` | `x/space/wbi/arc/search`（WBI 签名 + 匿名 buvid cookies） |
| `…/lists/<season_id>?type=season`、`/channel/collectiondetail?sid=` | `season` | `x/polymer/web-space/seasons_archives_list`（30 条/页） |
| `…/lists/<series_id>?type=series`、`/channel/seriesdetail?sid=` | `series` | `x/series/series` + `x/series/archives`（30 条/页） |
| `…/lists`（总览） | `lists` | `x/polymer/web-space/seasons_series_list`（20 条/页）逐个展开 |
| `…/lists/<id>` 没带 `type` | 自动判断 | 先查 `seasons_series_list` 判断是合集还是系列 |
| `/favlist?fid=`、`/dynamic` 等空间子页面 | 拒绝 | 提示改用投稿 / 合集 / 系列链接或逐个粘贴视频链接 |

- 输出：`source`（`kind`、`mid`、`id`、`name`、`uploader`、`total`）、`count`、`total`、`truncated`、`warnings[]`、`videos[]`（`bvid`、`title`、`url`、`duration`、`duration_text`、`pubdate`、`pubdate_text`）；总览链接额外带 `lists[]` 与每条视频的 `from`。按发布时间排序：默认 `--order asc`（旧→新），`--order desc` 新→旧，`--limit N` 取排序后的前 N 个。
- **UP 主投稿的风控**：`x/space/wbi/arc/search` 对机房 / 代理 IP 与请求频率很敏感，匿名请求常返回 `code -352（风控校验失败）` 或 `HTTP 412`。实测确认 WBI 签名本身无误（错误码不是 -403）：带匿名 buvid3 / buvid4、加 `dm_*` 指纹参数、换 curl 请求结果相同，属 IP 层风控。处理：不要连续重试；用登录态重试（`--cookies-from-browser chrome`、`--cookies <cookies.txt>`、`--cookie "SESSDATA=...; bili_jct=..."`）；登录态是否生效用 `scripts/login_check.py --cookies <path> --test-space <mid>` 一测便知（见上「Cookies」方式 3）；或改贴该 UP 主的合集 / 系列链接（另一组接口，通常不受影响）；或逐个粘贴视频链接。**实测（2026-12-31，本机代理出口）：同一 IP 同一时刻，匿名请求 `arc/search` 返回 HTTP 412（`request was banned`）；用 `login_check.py --login` 扫码登录后带同一 cookies 重试，nav `isLogin=true`，同一接口成功返回 UP 主 517327498 的 `total=507` 与第 1 页 30 条视频——登录态确实能解除该 IP 的投稿列表风控。**
- `--cookies-from-browser <browser>` 的实现：调用 `yt-dlp --cookies-from-browser <browser> --cookies <临时文件> --simulate --skip-download "notaurl"`，yt-dlp 退出时自动写出 Netscape cookies 文件（不发起网络请求），脚本再读出 `.bilibili.com` 的 cookie 作为 `Cookie` 头；找不到 `SESSDATA` 会明确报错。
- 其它实现细节：`seasons_archives_list` 虽然要传 `mid`，服务端实际只按 `season_id` 取数；`x/series/archives` 要求 `mid` 与系列归属一致（不匹配时 `page.total=0`）；`/lists/<id>` 带错 `type` 会查错接口，用不带 `type` 的链接让脚本自动判断即可。总览链接的请求数约为「列表数 × 每个列表的页数」，列表很多时先看 `warnings[]`。

### 批量并发准备（batch_prepare.py）

`expand_links.py` 回答「有哪些视频」，「展开之后怎么不逐个等」由 `scripts/batch_prepare.py` 解决：按视频并发抓字幕 / 音频、提取字幕文本、给出 verdict 与待转写清单（只用标准库线程池，内部并发调用 `download.py` 与 `extract_subtitles.py`）：

```bash
# 直接接聚合链接（内部先调 expand_links；--order / --limit 透传）
python scripts/batch_prepare.py --url "https://space.bilibili.com/<mid>/lists/<id>?type=season" --workers 3
# 或接 expand_links.py 的输出（文件，或 --links - 从 stdin 读）；输出写入临时目录
mkdir -p .content-digest
python scripts/expand_links.py --url "..." > .content-digest/links.json && python scripts/batch_prepare.py --links .content-digest/links.json
# 只抓字幕给 verdict，不下载音频
python scripts/batch_prepare.py --links .content-digest/links.json --skip-audio
```

- 工作目录：`<work-root>/<bvid>/`（`--work-root` 默认 `.content-digest`）；输入按 `bvid` 去重，非 B站链接跳过并记入 `warnings[]`。
- 两个阶段，每个阶段各自用大小为 `--workers`（默认 3，上限 8）的线程池：
  1. `subs`：并发抓 `info.json` + 字幕；有字幕就提取为带时间戳的 `transcript.txt` 并给出 `verdict`（与 `extract_subtitles.py` 同规则）；没有字幕记 `insufficient: 无字幕`；连 `info.json` 都拿不到记 `insufficient: 抓取失败` + `error`。
  2. `audio`：只对「需要转写且未抓取失败」的视频并发执行 `download.py --audio`；失败写 `audio_error`（并计入 `failed`）。
- 输出（JSON）：`videos[]`、`transcribe_jobs[]`（`{bvid, input_dir, output}`）、`ready` / `need_transcription` / `audio_ready` / `failed` / `workers` / `work_root` / `source` / `warnings[]`。`need_transcription` 只统计未失败且需要转写的条数，`failed` 是 `error` 非空的条数；`success` 在没有任何可用素材时为 `false`（无 `ok` 字幕、也无就绪转写任务；`--skip-audio` 时看无 `ok` 字幕且无待转写项），并附 `error` / `hint`。
- 转写不在 `batch_prepare.py` 里：把 `transcribe_jobs[]` 展开为 `run_local.py` 的 `--input-dir` / `--output` 成对参数，一次批量转写（共享模型，GPU 上限 3 线程）。
- 并发边界：下载 / 字幕提取 / 音频抓取是网络 IO 与本地解析，线程池并发安全（每个视频独立目录、`yt-dlp` 子进程互不干扰）；转写是 GPU 密集，交给 `run_local.py` 的共享模型多线程；抽帧是 CPU 密集的逐视频操作，没有批量化。
- cookies 与并发：传 `--cookies <file>` 时每个下载任务先把文件复制到 `tempfile.mkstemp(prefix="content-digest_ck_")` 临时文件再传给 yt-dlp（yt-dlp 退出时会把 cookie jar 写回 `--cookies` 文件，多任务共用同一文件会互相覆盖），任务结束即删除，原文件不被修改。`--cookies-from-browser` 由各 yt-dlp 进程自行读取浏览器 cookies，无此问题。`--cookie` 只用于 `--url` 时的展开。
- `--links -` 从 stdin 读 JSON：按 UTF-8（含 BOM）解码，失败退回系统代码页 / GBK，Windows 下 `python expand_links.py ... | python batch_prepare.py --links -` 不会因管道编码乱码。
- 字幕文本先写到 `transcript.txt`；若 `verdict != ok`，`transcribe_jobs[]` 的 `output` 也是同一个 `transcript.txt`，转写完成会覆盖为最终文本（与单视频流程步骤 3 → 4 一致）。
- 实测（本机，3 个 1 小时直播回放、均无字幕，字幕阶段约 6s + 音频阶段约 12s/个）：`--workers 3` 共 23.5s，`--workers 1`（顺序）66.0s，约 2.8×；单视频总耗时约 18s。

### 常见问题

| 现象 | 处理 |
|---|---|
| `no video formats found` | 换网络出口或隔几分钟再试；必要时加 cookies |
| 拿不到字幕 | 视频本身没字幕，走 `--audio` + `run_local.py` |
| 需要登录 | 加 `--cookies-from-browser chrome` |
| `download.py` 报「这是 B站的…链接，不是单个视频」 | 先用 `expand_links.py` 展开为视频链接，或用 `batch_prepare.py --url` 展开并并发准备素材 |
| B站图文专栏接口返回 `-352` / HTTP `412` | 专栏页面被切到旧版空壳且专栏接口触发风控：用 `--cookies assets/cookies/bilibili.txt` 或 `--cookie "SESSDATA=..."` 重试；`login_check.py --login` 扫码导出；仍失败如实告知 |
| B站图文 / 雪球图文请求 `--audio` / `--video` | 图文没有音视频：去掉 `--audio` / `--video` 用默认模式抓正文与图片 |
| `expand_links.py` 报 `-352` / HTTP `412` | UP 主投稿列表被风控：不要连续重试；加 cookies 登录态重试；或改贴合集 / 系列链接 |
| `--cookies-from-browser` 报 `Could not copy Chrome cookie database` / `Failed to decrypt with DPAPI` | Chrome / Edge 运行中锁库，或新版 v20 应用绑定加密：用 `scripts/login_check.py --login` 自动扫码登录导出，或改用扩展导出 cookies.txt 后 `login_check.py --cookies <path> --test-space <mid>` |
| 一批视频逐个处理太慢 | 用 `batch_prepare.py`（`--url` / `--links`）并发抓字幕与音频，再用 `transcribe_jobs[]` 一次批量转写（见上）；抽帧仍逐视频 |
| `batch_prepare.py` 个别条目 `error` / `audio_error` | 其余条目不受影响；按单个视频流程重试（先看 `videos[].error`：风控补 cookies、换网络或升级 yt-dlp） |
| 下载很慢 | B站限流，减少重试频率，或只取字幕 |

---

## 小红书（xiaohongshu.com）图文 / 视频笔记

### 抓取原理
- `download.py` 识别小红书链接后调用 `scripts/xhs_note.py`（纯标准库），读取笔记页 HTML 里的 `window.__INITIAL_STATE__`，取 `note.noteDetailMap[<id>].note`：标题、正文 `desc`、作者 `user.nickname`、发布时间 `time`（毫秒）、标签 `tagList`、图片 `imageList`；视频笔记另取 `video.media.stream`（h264 / h265 / av1 的 `masterUrl` / `backupUrls`、宽高、码率、`duration` 毫秒）、`video.consumer.originVideoKey` 与时长（`duration`，秒）。
- 图片按 `WB_DFT`（默认原图）→ `urlDefault` → 其它 `infoList` → `urlPre` 的顺序选源，保存到 `$WORK/images/01.jpg`、`02.jpg`…；`<笔记ID>.info.json` 沿用与 yt-dlp 相同的字段（`title` / `uploader` / `upload_date` / `webpage_url` / `description`），并附 `note_type`（`image` / `video`）、`has_video`、`duration`、`tags`、`images`、`interact`。
- 链接形态：`https://www.xiaohongshu.com/explore/<id>`、`/discovery/item/<id>?xsec_token=...`、以及 `xhslink.com` 短链（自动跟随跳转取得真实 ID）。

### 登录 / 风控

- 公开笔记通常不需要登录；出现 `HTTP 403/461`、页面无 `__INITIAL_STATE__`、`未找到笔记内容`、页面被重定向到 `/login` 或 `/404`（如 `error_code=300031`，链接缺少 `xsec_token`）时，说明需要登录、链接不完整或已失效：
  - 先请用户从 App / 网页重新走「分享 → 复制链接」拿**完整链接**（带 `xsec_token`）；
  - 仍失败时带 Cookie 重试：方式 1，浏览器登录小红书后导出 Netscape 格式 cookies.txt → `--cookies "<cookies.txt>"`；方式 2，从浏览器请求头复制 Cookie → `--cookie "a1=...; web_session=..."`；
  - 不要把 cookies 提交到版本库（`assets/cookies/` 已被 `.gitignore` 忽略）。
- 实测（2027-01-01，本机代理出口）：未登录请求探索页 / 笔记页被跳转 `/website-login/error?...error_code=300012`（安全限制）或 `/404/sec_...?...error_code=300031`（当前笔记暂时无法浏览，含带 `xsec_token` 的公开链接）；`xhs_note.parse_note_html` 对这类重定向统一报「笔记无法浏览（可能已删除、仅自己可见、触发风控 / 需要登录，或链接缺少 xsec_token）」，按上面步骤处理，不要连续重试。
- 抓取失败就如实告知，不要凭标题 / 封面猜正文。

### 视频笔记

- `has_video: true` 的笔记也有 `imageList`（封面 / 画面帧），默认仍先抓正文与封面，`duration` 为秒数。
- `--video` / `--audio` 由 `xhs_note.fetch_media` 直接用 `video.media.stream` 里的视频流地址下载（不经 yt-dlp）：

```bash
python scripts/download.py --url "URL" --output "$WORK" --audio        # → <id>.m4a（ffmpeg 抽音频）
python scripts/download.py --url "URL" --output "$WORK/video" --video  # → <id>.mp4（默认 720p）
```

- `--video` 默认 720p：按**短边**选（竖屏 1080×1920 记 1080、720×1280 记 720），取不超过 `--max-height` 的最高分辨率，同分辨率优先 h264；输出 `<笔记ID>.mp4`。
- `--audio` 选最小可下载流，下载后用 `ffmpeg -vn -c:a copy` 抽成 `<笔记ID>.m4a`（copy 失败则转 AAC 192k）；没有 `ffmpeg` 或抽取失败时，把完整媒体流保存为 `<笔记ID>.m4a` 并给出 warning（faster-whisper 用 PyAV 仍可解码转写）。
- 没有可用 stream 地址时回退 `video.consumer.originVideoKey` → `https://sns-video-bd.xhscdn.com/<key>`；都失败才报错并提示 cookies。
- 小红书视频没有平台字幕，要文字内容就走 `--audio` + `run_local.py` 本地转写；需要画面时再 `--video` + `extract_frames.py`。

### 常见问题

| 现象 | 处理 |
|---|---|
| `HTTP 403` / `HTTP 461` | 需要 Cookie：`--cookie` 或 `--cookies` |
| `页面中没有 __INITIAL_STATE__` | 页面结构变化或需要登录；先确认浏览器能打开，再带 Cookie 重试 |
| `未找到笔记内容` | 笔记已删除 / 仅自己可见，或分享页不是笔记页 |
| 部分图片 `failed_images` | 单张 CDN 失败不影响其它图片；在笔记「限制」行写明失败张数 |
| `小红书图文笔记没有音频/视频` | 该笔记是图文，去掉 `--audio`/`--video` 用默认模式 |
| 页面跳到 `/website-login/error`（300012）或 `/404/sec_...`（300031） | 触发风控 / 需要登录：从 App 重新复制完整分享链接（带 `xsec_token`），并用 `--cookie` / `--cookies` 重试，不要连续重试 |
| 视频流下载失败 / 403 | 确认链接在浏览器可播放；用 `--cookie` / `--cookies` 重试；仍失败如实告知 |

---

## 雪球（xueqiu.com）图文

### 抓取原理
- 支持链接：`https://xueqiu.com/<用户ID>/<帖子ID>`（`www.xueqiu.com` 同，query 忽略）；主页、个股页（`/S/SH600519`）、行情页等不支持，会报「不是雪球图文帖链接」。
- `download.py` 识别后调用 `scripts/xueqiu_note.py`（纯标准库）：读取帖子页 HTML 里的 `window.SNOWMAN_STATUS = {...}`（完整状态 JSON），取 `text`（全文 HTML，比被截断的 `description` 完整）、`title`、作者 `user.screen_name`、`created_at`（毫秒）、`pic` / `pic_sizes` / `image_info_list`、`tags` / `topic_title`、互动计数。
- 正文转换：`<br/>` / `<p>` / `<li>` / 块级标签保留换行与 `- ` 列表，`<a>` 保留链接文字（如 `$贵州茅台(SH600519)$`），去标签、去 `&nbsp;` / 零宽字符，压缩空行。
- 图片：`pic` 按逗号拆开，去掉 `!thumb.jpg` 等缩略后缀取原图（`https://xqimg.imedao.com/...`），宽高取 `pic_sizes` / `image_info_list`，按原顺序保存到 `$WORK/images/01.jpg…`。
- 笔记 ID 为 `xq<帖子ID>`，info.json 字段与 yt-dlp / 小红书 info.json 兼容；`content_type` 为 `status`（普通帖）或 `article`（长文 `is_column`），`note_type` 为 `image` / `text`，`has_video` 仅记录状态里是否带视频信息（不下载视频）。
- 公开帖通常无需登录（直接抓页面即可）；需要登录或触发风控时用 `--cookie` / `--cookies` 传入雪球 cookies（`xq_a_token` 等）。实测（2027-01-01，本机代理出口）：`7442138062/423107570`（长文 + 1 图）与 `3416017470/423106442`（3 图）匿名抓取成功，图片可正常下载。

### 常见问题

| 现象 | 处理 |
|---|---|
| `未找到帖子内容` / 页面被跳到登录页 | 帖子可能已删除、仅登录可见或触发风控：确认链接可在浏览器打开；必要时用 `--cookie` / `--cookies` 重试；仍失败如实告知 |
| `不是雪球图文帖链接` | 只支持 `xueqiu.com/<用户ID>/<帖子ID>`；主页 / 个股页 / 行情页请换成具体帖子链接 |
| 部分图片 `failed_images` | 单张 CDN 失败不影响其它图片；在笔记「限制」行写明失败张数 |

---

## 跨平台注意

| 问题 | 处理 |
|---|---|
| 解释器命令名不同 | 有的系统只有 `python3`，有的只有 `python`；以能运行 `setup_check.py` 的为准，文档命令中的 `python` 自行替换 |
| 缺 ffmpeg | 用系统包管理器安装，或下载静态包后确保 `ffmpeg` / `ffprobe` 在 `PATH`，或设置 `CONTENT_DIGEST_FFMPEG_DIR`；重开终端后 `ffmpeg -version` 验证 |
| 路径含空格 / 中文 | 脚本内部统一 UTF-8；调用时给路径加引号 |
| 路径过长报错 | 把 `WORK` 放在较浅的目录，如 `<临时目录>/cd/<id>` |
| 安全软件拦截子进程 | 将 ffmpeg 及所用 Python 解释器加入白名单 |

---

## 通用建议

### 字幕质量判断
1. 人工字幕 > B站 AI 字幕。
2. 文件名带 `zh` / `zh-Hans` 的多为人工或平台中文轨。
3. `extract_subtitles.py` 返回的 `coverage` 低于 0.6，或 `char_count` 低于 300，就该补转写。

### 转写选择（仅本地模型，无在线 API）
| 场景 | 建议 |
|---|---|
| 默认 / 追求质量 | `run_local.py`（默认 `--model turbo`）；中文加 `--language zh` |
| 没有系统 ffmpeg | `pip install faster-whisper`（PyAV 解码，不需要系统 ffmpeg） |
| 首次试用、只想看个大概 | `--model tiny`（75MB，几秒下完） |
| 有 N 卡 | 保持默认 `--device auto`：有可用 CUDA 用 GPU（优先 float16，不支持时退 int8 / default），初始化 / 推理失败自动回落 CPU；Windows 下脚本自动把 pip 安装的 `site-packages/nvidia/*/bin`（cublas / cudnn / cuda_nvrtc）加入 DLL 搜索路径，无需手动改 PATH；只有强制 `--device cuda` 且缺 CUDA 运行库时才会报错（如 cublas / cudnn 相关库找不到） |
| 单条长音频 | 默认开批推理（`--batch-size 8`，把多个 30 秒窗口打包进 GPU）；显存紧张就调小，或 `--batch-size 1` 关闭；版本过旧 / 失败自动回落逐段。想更快：`--beam-size 1`（贪心解码，省约 10%~25% 解码耗时，质量略降）；不需要时间戳时不要传 `--timestamps`（自动无时间戳解码，少生成时间戳 token，约省 5%~15%） |
| 多条视频批量 | `--input-dir` / `--output` 成对重复传入。所有音频共享同一个已加载模型的多线程作业并发：模型只加载一次、不复制显存，GPU 推理由 CTranslate2 排队串行，线程只把一条音频的 CPU 预处理（解码 / VAD / 特征提取）与另一条音频的 GPU 推理重叠。`--workers` 默认 `0`=自动（GPU 下用满上限 3），`1`=顺序，`2+`=指定线程数；上限 `min(3, CPU 核数, 音频数)`，CPU 推理或未检测到 CUDA / 回落 CPU 时上限为 1，超限请求自动限制并在 stderr 说明。实测（RTX 4050 6GB）：3×2 分钟 small 约快 8%，3×6 分钟 small 约快 11%，3×2 分钟 turbo 约快 6%；4 线程起受 GIL / 内存竞争反而变慢，所以封顶 3。旧的多进程方案（每个音频起一个子进程、各加载一次模型 + 各自显存）已废弃——3×2 分钟 small 顺序 10.4s、2 进程 15.9s（模型重复加载 + GPU 争用），现在并发不会比顺序慢 |

模型首次使用会下载：`tiny`≈75MB、`small`≈480MB、`turbo`≈1.6GB，缓存在 `~/.cache/huggingface`（可用 `HF_HOME` 调整）。
模型已缓存时脚本自动置 `HF_HUB_OFFLINE=1` 离线加载、跳过联网校验；未缓存才联网下载。需要镜像或代理时由使用方设置 `HF_ENDPOINT` / `HF_HUB_OFFLINE` / `HTTPS_PROXY`，本副本不内置任何镜像地址。
本地转写用 `scripts/run_local.py` 启动，会自动挑装有 faster-whisper 的解释器：`CONTENT_DIGEST_PYTHON`（真实环境变量优先；未设置时读技能目录 `config.env`，模板 `config.example.env`，也可用 `CONTENT_DIGEST_CONFIG` 指向其它文件）> 当前解释器 > PATH 上的 `python3` / `python` > 常见 venv 目录（`~/venvs/*`、`~/.venvs/*`、`~/.virtualenvs/*`；Windows 另有 `<盘符>:/venvs/*`）。新电脑安装：独立 venv 执行 `pip install -r requirements-whisper.txt`（固定 `faster-whisper==1.2.1`），再运行 `python scripts/setup_check.py`——首次运行会自动探测解释器并把绝对路径写入 `config.env` 的 `CONTENT_DIGEST_PYTHON`（无需手工编辑；已有有效配置不覆盖，失效路径自动更新；`--init` 强制刷新，`--no-init` 只检查），并确认 `config_init`、`local_whisper_version` 与 `audio_transcribe_local`。

CPU（int8，约 12 核）速度参考：

| 模型 | 速度 | 30 分钟视频约需 |
|---|---|---|
| `small` | 约 2.3× 实时 | 13 分钟 |
| `turbo` | 约 1.3× 实时 | 23 分钟 |
| `tiny` | 快，但中文识别错误明显 | 不建议用于正式总结 |

有 NVIDIA 显卡且装好 CUDA 运行库时，`--device cuda` 可以比 CPU 快数倍。

### 抽帧预算
- 默认策略 `dual`、默认 `--max-frames 24`；该值是上限不是必然产出（格内画面没变化时只留一个锚点）。
- 幻灯片 / 代码演示：`--scene-threshold 0.20–0.30`（更敏感）；实拍：`0.35–0.45`。
- `--coverage-share` 控制预算里锚点保底的比例（默认 0.5，1.0 等价纯均匀）；`--max-gap` 直接指定期望的最大空档秒数（格子吃满预算、不再分配场景点；预算不足时实际空档会大于设定值）。
- 旧的等间隔采样用 `--strategy uniform --interval 30`；`--interval` 在 `dual` 下被忽略。
- 需要看某一段细节时，可以再跑一次并配合 `--max-width 1600` 提高可读性。

### 清理

```bash
rm -rf "$WORK"   # 先确认 $WORK 确为 .content-digest/ 下的临时目录
```

`<UP 主或作者>/<yyyymmdd>-<标题简述>.md` 下的笔记是交付物，不要清理。
