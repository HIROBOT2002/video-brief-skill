---
name: content-digest
description: content-digest 有两条主线，按笔记模板分流：① 内容知识笔记——把 B站（视频、专栏 / 图文动态、UP 主投稿 / 合集 / 系列链接）、小红书（图文、视频）与雪球图文整理成值得反复阅读、精炼好查的知识库笔记，B站视频优先抓官方 / 自动字幕，不足时用本地 Whisper 转写音频（不使用在线 API），画面承载信息时抽关键帧，图文与图片逐张读取；结果按作者建文件夹、以「发布日期-标题」命名，按 references/note_template.md 写成 Markdown 知识笔记：普通笔记按体量总字数上限写「原标题 → 摘要 → 按主题展开 → 来源 / 限制」，面试题库、考点清单等以可独立检索的题目 / 知识点为主体的内容按 K 类知识清单保留全部原文单元并做覆盖核对，关系清晰处可配轻量 Mermaid 插图；也支持把一份或一批本地笔记文件（markdown / txt / html / docx / pdf 等）聚合成一篇由 AI 自行起名的知识笔记（N:1，按情况决定是否压缩），或把新笔记增量并入成熟知识笔记。② 内容作品灵感笔记——从小说、电影、剧集、动画、漫画中按 D00–D15 十六维提炼可复用、可迁移的创作写法，默认只交付一篇 D00–D15 Markdown 灵感笔记（输出到与文件同名的文件夹「作品名-作者/导演/作品名-作者/导演.md」，按 references/work_note_template.md），不做剧情复述。当用户给出 B站视频 / 图文、小红书或雪球链接、B站 UP 主 / 合集 / 系列链接，要求总结、归纳方法、回答「这个视频 / 这篇图文讲了什么、里面提到哪些步骤」时用知识笔记主线；当用户说「拆解这部作品」「提炼写法」「积累灵感」「整理作品笔记」「拆书」「拉片」时用作品灵感笔记主线。
---

# 内容消化：知识笔记与作品灵感笔记

content-digest 产出两类互不替代的笔记，按**笔记模板**分流：**内容知识笔记**（`references/note_template.md`）把 B站视频 / 图文、小红书图文 / 视频、雪球图文与本地笔记整理成可反复阅读、精炼好查的知识笔记；**内容作品灵感笔记**（`references/work_note_template.md`）从小说 / 电影 / 剧集 / 动画 / 漫画中提炼可复用、可迁移的创作写法（D00–D15）。

## 两条主线（先按任务分流）

| 主线 | 回答什么问题 | 输入 | 笔记模板 | 默认产物 |
|---|---|---|---|---|
| **内容知识笔记** | 看完能学会什么：知识、方法、观点、考点 | B站视频 / 图文 / 聚合链接、小红书图文 / 视频、雪球图文、本地笔记（N:1 聚合 / 增量更新） | `references/note_template.md`（普通 / K 类 / N:1 / Mermaid） | 链接类 `./<作者>/<yyyymmdd>-<标题简述>.md`；本地笔记 N:1 为 `./XX.md`（AI 自行起名）；均见「保存笔记（内容知识笔记）」 |
| **内容作品灵感笔记** | 这部作品怎么写的、为什么可能有效、以后怎么借鉴 | 作品名，或小说 / 电影 / 剧集 / 动画 / 漫画的原始素材（正文、字幕、章节等）与公开资料 | `references/work_note_template.md`（D00–D15 十六节） | `<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`（输出文件夹与笔记文件同名；用户指定目录时放其同名子文件夹） |

- **分流判据**：要的是「知识 / 方法 / 观点 / 考点」→ 知识笔记；要的是「作品本身的写法、机制与可迁移灵感」→ 作品灵感笔记。同一份素材也可能按目的走任一主线（例如用一段解读视频学知识 → 知识笔记；拆解一部小说 / 电影怎么写 → 作品笔记），但两类笔记不混写在同一篇里：不把 D00–D15 套给知识笔记，也不把 S/M/L/XL 字数上限、K 类知识清单或 Mermaid 配额套给作品笔记。
- 两条主线的流程分别在下方「内容知识笔记：支持平台与输入…」与「内容作品灵感笔记（D00–D15）」两节；环境约定与文件呈现方式两者共用。

## 内容知识笔记：支持平台与输入

| 平台 | 链接形态 | 抓取方式 | 素材 |
|---|---|---|---|
| 哔哩哔哩（B站）视频 | `bilibili.com/video/…`、`b23.tv` | yt-dlp | 字幕、音频转写、关键帧 |
| 哔哩哔哩（B站）图文 | 专栏 `bilibili.com/read/cv<id>`、`/read/mobile?id=<id>`、图文动态 `bilibili.com/opus/<id>`（`m.bilibili.com` 同）、`t.bilibili.com/<id>`、`b23.tv` 短链（自动跟随跳转识别） | 内置 `scripts/bili_note.py`（纯标准库；专栏页面无数据时回退 `x/article/view` 接口） | 标题、正文、全部图片（页面封面 + 正文配图） |
| 哔哩哔哩（B站）聚合链接 | UP 主 `space.bilibili.com/<mid>`（`/video`）、合集 `…/lists/<id>?type=season`、系列 `…/lists/<id>?type=series`、旧版 `/channel/collectiondetail?sid=`、`/channel/seriesdetail?sid=`、总览 `…/lists` | 内置 `scripts/expand_links.py`（纯标准库）展开 + `scripts/batch_prepare.py` 并发准备 | 先展开为视频列表，再并发抓取全部视频的字幕 / 音频，最后逐个写笔记 |
| 小红书（图文 / 视频） | `xiaohongshu.com/explore/<id>`、`/discovery/item/<id>`、`xhslink.com` 短链 | 内置 `scripts/xhs_note.py`（图文：正文 + 全部图片；视频：元信息 + 视频流直连下载） | 图文：标题、正文、全部图片；视频：正文、封面、视频 / 音频（本地转写 + 关键帧） |
| 雪球（图文） | `xueqiu.com/<用户ID>/<帖子ID>`（`www.xueqiu.com` 同） | 内置 `scripts/xueqiu_note.py`（纯标准库） | 标题、正文（HTML 转纯文本）、全部图片 |
| 本地笔记聚合（N:1）与增量更新 | 新建：`.md` / `.markdown` / `.txt` / `.html` / `.docx` / `.doc` / `.pdf` 文件或目录；增量：成熟知识笔记（`--base`）+ 一份或数份新笔记 | 内置 `scripts/ingest_notes.py`（md / txt / html / docx 纯标准库；pdf 需 `pdftotext` 或 Python PDF 库；`.doc` 需 antiword） | 全部来源合并为一篇知识笔记（按情况决定是否压缩）；或把新笔记并入成熟笔记（保留原结构，来源编号顺延） |

- 在线链接仅支持 B站（视频 / 图文 / 聚合链接）、小红书（图文 / 视频）与雪球（图文）；本地笔记文件走下方「已有笔记聚合（N:1）与增量更新」。其他平台的链接 `download.py` 会直接返回「不支持的链接」，不要尝试绕过，如实告诉用户当前支持的范围。
- B站聚合链接（UP 主空间 / 合集 / 系列 / 总览）先用 `expand_links.py` 展开为视频链接（见步骤 2），再用 `batch_prepare.py` 按视频并发抓字幕 / 音频；`download.py` 不直接接受聚合链接，会报错并提示先展开。
- **B站图文**（专栏 / 图文动态）按图文笔记处理：默认模式抓正文与全部图片，不走步骤 3–5，直接读正文 + 逐张读图写笔记；专栏页偶发的旧版空壳会自动回退专栏接口（风控时带 `--cookies` / `--cookie`）。
- **小红书图文笔记**默认抓正文 + 全部图片（`has_video: false`）：图片就是全部素材，没有字幕和音频，**跳过步骤 3、4、5**，直接逐张读图并写笔记。
- **小红书视频笔记**（输出 `has_video: true`、`duration` 为秒数）先按默认模式抓正文与封面，再走视频流程：`--audio` 下载音频（直连笔记数据里的视频流）→ 步骤 4 本地转写；需要画面时 `--video` 下载视频 → 步骤 5 抽帧；无平台字幕，文字内容靠本地转写。
- **雪球图文**（`xueqiu.com/<用户ID>/<帖子ID>`）按图文笔记处理：解析帖子页里的完整状态 JSON，HTML 正文转纯文本并下载全部图片，不走步骤 3–5，直接读正文 + 逐张读图写笔记。
- 本地笔记聚合（N:1）与增量更新不走抓取 / 转写 / 抽帧：见下方「已有笔记聚合（N:1）与增量更新」。

## 环境约定

- 脚本、参考文档与模板都用相对本 SKILL.md 所在目录的路径：`scripts/<name>.py`、`references/<name>.md`、`assets/<name>`。若目标 agent 要求绝对路径，自行拼接技能安装目录。
- 解释器：任何可用的 Python 3.9+。下文命令以 `python` 为例，类 Unix 环境若只有 `python3` 请自行替换。
- 临时工作目录：当前工作目录下的 `.content-digest/<内容ID>/`，不要写到技能目录里。下文用 `WORK` 代指，例如 `WORK=".content-digest/BV1xx411c7BF"`。
- 作品灵感笔记与底稿：当前工作目录下的 `<作品名>-<作者/导演>/`（输出文件夹与笔记文件同名；用户指定目录时以用户为准），不要写到技能目录里；笔记文件为其中的 `<作品名>-<作者/导演>.md`，底稿、章卡、`reading/` 等也放同一文件夹。
- 依赖：B站视频需要 `yt-dlp`；`ffmpeg` / `ffprobe` 推荐（抽音频、抽帧、小红书视频抽音频、字幕转 srt），缺失时按「降级矩阵」处理，不要卡住整个流程；语音转写**只支持本地** `faster-whisper`（备选 `openai-whisper`），不需要任何 API key。B站图文（`bili_note.py`）、小红书图文 / 视频（`xhs_note.py`）、雪球图文（`xueqiu_note.py`）抓取与 B站聚合链接展开（`expand_links.py`）只用 Python 标准库（`--cookies-from-browser` 会借用 `yt-dlp` 导出浏览器 cookies）；小红书视频抽音频用 `ffmpeg`，缺 ffmpeg 时保留完整媒体流为 `.m4a` 供转写；批量准备 `batch_prepare.py` 也只用标准库线程池，内部并发调用 `download.py` / `extract_subtitles.py`。
- 可选配置（全部可留空）：复制 `config.example.env` 为技能目录下的 `config.env`（已被 `.gitignore` 忽略，不要提交），脚本启动时自动读取；已存在的同名环境变量优先于 `config.env`；也可用 `CONTENT_DIGEST_CONFIG` 指向其它配置文件。
  - `CONTENT_DIGEST_PYTHON`：装有 `faster-whisper` 的 Python 解释器绝对路径（写在 `config.env` 或环境变量；不设则自动探测）。首次运行 `setup_check.py` 探测到可用解释器时，会自动把路径写入 `<技能目录>/config.env`（文件不存在则创建），无需手工编辑。
  - `CONTENT_DIGEST_FFMPEG_DIR`：`ffmpeg` / `ffprobe` 所在目录（不设则要求已在 `PATH`）。
  - `HF_ENDPOINT` / `HF_HOME`：HuggingFace 镜像与模型缓存目录（网络受限时由使用方自行设置）。
  - `HTTPS_PROXY` / `HTTP_PROXY`：访问 B站 / 小红书 / 雪球等站点所需的代理（yt-dlp 与脚本均会读取）。
  - `WHISPER_DISABLE_VAD=1`：强制关闭 VAD（默认开启；VAD 把语音全滤掉，或 onnxruntime 缺失 / 加载失败时，脚本会自动关闭 VAD 重试）。
- 工具映射：文中「查看关键帧」「读取图片」「展示文件」等动作，由目标 agent 用自己的文件读取 / 多模态读图 / 文件输出能力完成；读不了图片时直说「未做画面分析 / 未读图」，不要假装看过。
- 笔记聚合依赖：`scripts/ingest_notes.py` 的 md / txt / html / docx 抽取只用标准库；PDF 需 `pdftotext`（poppler）或 `pypdf` / `PyMuPDF` / `pdfplumber` / `pdfminer` 之一；旧版 `.doc` 需 `antiword` 或先另存为 `.docx` / `.pdf` / `.md`。

## 已有笔记聚合（N:1）与增量更新

用户给的是一个或一批本地知识笔记文件（markdown / txt / html / docx / pdf 等，可混合，也可给目录）时，或给出「一篇成熟知识笔记 + 一份或数份新笔记」要求把新笔记并入时，不走步骤 1–5：

```bash
# 新建聚合：一份或一批笔记 → 一篇新知识笔记
python scripts/ingest_notes.py --inputs "notes/a.md" "notes/b.pdf" "notes/c.docx" --output-dir ".content-digest/notes-legacy"

# 增量更新：一份或数份新笔记加入一篇成熟知识笔记
python scripts/ingest_notes.py --inputs "notes/new.md" --base "知识库/成熟笔记.md" --output-dir ".content-digest/notes-update"
```

- 输出 JSON：`mode`（`aggregate` / `incremental`）、`work_dir`、`combined_file`（`sources.md`：新建时每份来源以 `# [来源 NN]` 分段；增量时 `# [现有笔记]` 为成熟笔记底稿、新来源 `# [来源 NN]` 从成熟笔记已有最大编号 + 1 顺延）、`manifest_file`、`base`（增量时给出 `path` / `title` / `char_count` / `text_file` / `source_offset` / `next_source_index`）、`sources[]`（序号、文件名、格式、标题、作者 / 发布日期 / 链接、char_count、pages、extractor、duplicate_of、error / hint、warnings）与 `warnings`。
- 读取 `combined_file`（必要时看 `sources.json` 与成熟笔记原文件），按 `references/note_template.md`「笔记聚合（N:1）与增量更新」写 **一篇** 知识笔记：仍按内容结构判普通 / K 类；**是否压缩按情况决定**（用户要求精简、来源高度重叠或篇幅明显冗余时可压缩；要全量资料或做增量更新时以保留为主；关键条件、数字、反例、步骤不删）；来源逐份列出，覆盖核对逐来源写 M / C。
- 新建聚合：H1 与文件名由 AI 按内容主题自行起名 `XX`，输出 `./XX.md`（用户指定名称或位置优先）；同名已存在先确认或换名。
- 增量更新：默认沿用成熟笔记的标题与文件名、原地写回；保留其结构、既有知识点与来源编号，新内容按主题并入现有章节 / 条目或新增章节，新来源编号顺延，更新来源行与覆盖核对（原来源 M/C 保留）；不推倒重写；完成后向用户简要说明新增 / 合并 / 冲突 / 压缩项。
- 某来源 `error` 非空（如旧版 `.doc` 无 antiword、扫描版 PDF 无文本层）→ 如实写进笔记「限制」行或告知用户，不编造该来源内容；扫描 PDF 可由具备视觉能力的 agent 逐页读图补充。

## 工作流程（内容知识笔记）

### 步骤 1：依赖检查

```bash
python scripts/setup_check.py
```

输出末尾是 JSON：`missing_required`（缺了就做不了）、`degraded`（缺了只是少一条能力）、`capabilities`（能力矩阵，含 `bilibili_note`、`xiaohongshu_note`、`xiaohongshu_video`、`xueqiu_note`、`bilibili_links`、`notes_ingest`、`notes_pdf`）、`config_init`（自动配置结果：`written` / `action` / `file` / `value`）。`local_whisper_python` 非空表示已找到装有 `faster-whisper` 的解释器，转写直接用步骤 4 的 `run_local.py`，不用再让用户安装。

- **首次安装自动写配置**：探测到可用解释器且配置文件还没有有效的 `CONTENT_DIGEST_PYTHON` 时，`setup_check.py` 自动把解释器的绝对路径写入 `config.env`（输出 `[INIT]`，JSON `config_init.written: true`），首次安装不必手工编辑配置；已有有效配置不覆盖，指向失效路径会自动更新；`--init` 强制重新探测写入，`--no-init` 只检查不写。探测顺序：`CONTENT_DIGEST_PYTHON`（环境变量或 `config.env`）→ 当前解释器 → `PATH` 上的 `python3` / `python` → 激活的 venv / conda → 常见 venv 目录（`~/venvs/*`、`~/.venvs/*`、`~/.virtualenvs/*`，Windows 另有 `<盘符>:/venvs/*`）。

缺项时先告诉用户缺什么、怎么装，再决定是否继续：

- `yt-dlp`：`pip install -U yt-dlp`（或系统包管理器 / 可执行文件）。
- `ffmpeg` / `ffprobe`：用系统包管理器安装，或下载静态包并把可执行文件目录加入 `PATH`（或设置 `CONTENT_DIGEST_FFMPEG_DIR`）。
- 本地转写：`pip install faster-whisper`（推荐；建议按下方「本地 Whisper 安装与配置」装进独立 venv 后重跑 `setup_check.py`，会自动写入配置）；备选 `pip install openai-whisper`（需系统 ffmpeg）。转写只用本地模型，不需要任何 API key。

只报当前任务真正需要的缺项：走字幕路线缺 `ffmpeg` 不影响完成总结；B站图文、小红书图文、雪球图文只需要 Python（标准库），不依赖 `yt-dlp` / `ffmpeg`；小红书视频不需要 `yt-dlp`（抽音频用 `ffmpeg`，缺失时降级保留媒体流）。

### 步骤 2：抓取素材与元信息

```bash
WORK=".content-digest/<内容ID>"
python scripts/download.py --url "CONTENT_URL" --output "$WORK"
```

输出 JSON 里的 `video_id`（小红书为 `note_id`，两者都会给）可直接用于目录命名：`WORK=".content-digest/<id>"`。

**B站聚合链接（UP 主投稿 / 合集 / 系列 / 总览）**

用户给的是 UP 主空间、合集、系列或「合集与系列」总览链接（见「支持平台」）时，先展开为视频列表，再用 `batch_prepare.py` 按视频**并发**抓取字幕 / 音频并判定是否需要转写（等价于对 `videos[]` 里每个视频跑步骤 2–3、需要时再跑步骤 4 的音频下载，但并行进行）：

```bash
# 方式 A：展开 + 并发准备一条命令（--order asc|desc，--limit N 只取排序后的前 N 个）
python scripts/batch_prepare.py --url "CONTENT_URL" --workers 3

# 方式 B：先展开保存到临时目录（可先看列表、让用户确认规模），再并发准备
mkdir -p .content-digest
python scripts/expand_links.py --url "CONTENT_URL" > .content-digest/links.json
python scripts/batch_prepare.py --links .content-digest/links.json --workers 3
```

`expand_links.py` 输出 JSON：

- `source`：`kind`（`space` / `season` / `series` / `lists`）、`mid`、`id`、`name`、`uploader`、`total`；`count` 是本次返回的视频数，`truncated` 表示是否因 `--limit` 截断，`warnings[]` 记录被截断或展开失败的子列表。
- `videos[]`：`index`、`bvid`、`title`、`url`、`duration`、`duration_text`、`pubdate`、`pubdate_text`；总览链接（`/lists`）的每条视频还带 `from`（所属合集 / 系列）以及顶层 `lists[]` 列表。`videos[].url` 就是后续步骤的 `CONTENT_URL`；`bvid` 可直接用作 `$WORK=".content-digest/<bvid>"`。
- 排序与截取：默认按发布时间从旧到新（`--order asc`）；只要最新几条用 `--order desc --limit N`；`--limit N` 取排序后的前 N 个。
- **规模先确认**：`count` 很大（例如 >10）时先把条数、总时长（`sum(duration)`）和标题列表告诉用户，确认是全部处理还是先用 `--limit` 取一部分，不要不问就开跑几小时的转写。
- **风控**：合集 / 系列 / 总览接口不需要登录；**UP 主投稿列表**接口（`x/space/wbi/arc/search`）容易触发 B站风控（`code -352` / HTTP `412`），常见于机房或代理 IP、短时间多次请求。遇到时**不要连续重试**：加 `--cookies-from-browser chrome`（或 `--cookies <cookies.txt>`、`--cookie "SESSDATA=...; bili_jct=..."`）用登录态重试；仍失败就如实告知，并建议改用该 UP 主的合集 / 系列链接，或逐个粘贴视频链接。登录态是否真的放行，先用 `python scripts/login_check.py --cookies <cookies.txt> --test-space <mid>` 验证（或 `--login` 自动弹出浏览器扫码登录并导出 cookies），一次导入 + nav 校验 + 投稿接口第 1 页实测，不要反复盲试。

`batch_prepare.py` 输出 JSON（每个视频用独立目录 `<work-root>/<bvid>/`，默认 `.content-digest/`）：

- `videos[]`：在展开字段基础上增加 `work_dir`、`uploader`、`upload_date`、`verdict`（`ok` 或 `insufficient: …`）、`char_count`、`coverage`、`needs_transcription`、`transcript`（字幕文本 `<work_dir>/transcript.txt`）、`transcribe_output`（转写输出路径，同为 `transcript.txt`）、`subtitle_files`、`audio_files`、`info_json`、`error`；单个视频失败不影响其它视频，原因写在该条 `error`（音频失败另有 `audio_error`）。
- `transcribe_jobs[]`：需要转写且音频已就绪的 `{bvid, input_dir, output}`；顶层 `ready`（字幕已够用）、`need_transcription`、`audio_ready`、`failed` 是各自条数，`warnings[]` 汇总去重、截断与子列表失败提示。
- **并发边界**：字幕抓取、字幕文本提取、音频抓取按视频在线程池里并发（`--workers` 默认 3，上限 8；只做网络 IO 与本地解析；传 `--cookies` 文件时每个任务用临时副本，避免 yt-dlp 回写互相覆盖）。转写不在这里做：把 `transcribe_jobs[]` 展开成 `--input-dir` / `--output` 成对参数，**一次**调用 `run_local.py` 批量转写（共享一个模型、GPU 上限 3 线程，见步骤 4），例如 `python scripts/run_local.py --input-dir ".content-digest/BV1" --output ".content-digest/BV1/transcript.txt" --input-dir ".content-digest/BV2" --output ".content-digest/BV2/transcript.txt" --model turbo --timestamps`。抽帧（步骤 5）仍是逐视频的 CPU 密集型操作，只对需要画面分析的视频执行。
- **后续步骤**：`verdict=ok` 的直接进步骤 5–6；`transcribe_jobs[]` 里的转写完成后（`transcript.txt` 就绪）进步骤 5–6；`error` 非空的按单个视频流程（步骤 2–4）重试或如实告知。`--skip-audio` 只抓字幕给 verdict、不下载音频（先看哪些视频需要转写时用）；`--cookies-from-browser` / `--cookies` 同时用于下载与（`--url` 时）展开，`--cookie` 只用于展开。最后按步骤 6 逐篇写成 `./<UP 主>/<yyyymmdd>-<标题简述>.md`。

**B站（视频）**

- 这一步只写 `*.info.json` 和字幕文件，几秒完成。
- B站需要登录才给字幕时追加：`--cookies-from-browser chrome`（也支持 edge / firefox / safari 等浏览器，取决于 yt-dlp）。手动导出的 cookies 用 `--cookies <路径>` 传入。
- 平台自动选字幕语言：B站取全部可用轨道（排除弹幕，`--sub-langs all,-danmaku`）；要换语言用 `--sub-langs`。
- 有 `ffmpeg` 时顺手把字幕转成 `srt`；没有就保留 `vtt`，解析脚本两种都吃。
- 输出 JSON 里 `subtitle_files` 为空（或 `success` 为 false 且错误信息提示无字幕），说明该视频没有可用字幕，直接进步骤 4。

**B站图文（专栏 / 图文动态）**

- 同一命令即可：`download.py` 识别 `/read/cv…`、`/read/mobile?id=…`、`/opus/…`、`t.bilibili.com/…` 与指向图文的 `b23.tv` 短链后调用 `bili_note.py`，写出 `<笔记ID>.info.json`（专栏为 `cv<id>`、动态为 `opus<id>`），并把全部图片（页面顶部封面 + 正文配图，按原顺序去重）保存到 `$WORK/images/01.jpg`、`02.jpg`…
- 输出 JSON 关键字段：`content_type`（`article` 专栏 / `opus` 图文动态）、`note_type`（`image` / `text`）、`char_count`、`image_count`、`image_files`、`failed_images`、`warnings`。
- 专栏 `/read/cv<id>` 偶尔被服务端切到没有数据的旧版页面，脚本会自动改用 `x/article/view` 接口读取（正文段落与页面同构）；该接口在机房 / 代理 IP 上可能返回 `-352` 风控，此时用 `--cookies assets/cookies/bilibili.txt`（或 `--cookie "SESSDATA=..."`；`scripts/login_check.py --login` 可扫码导出）重试。
- 图文不需要字幕、转写与抽帧，直接跳到步骤 6（读正文 + 逐张读图 + 写笔记）；请求 `--audio` / `--video` 会明确报错。

**小红书（图文 / 视频笔记）**

- 同一命令即可：`download.py` 识别小红书链接后调用 `xhs_note.py`，解析笔记页里的 `__INITIAL_STATE__`，写出 `<笔记ID>.info.json`，并把全部图片按原顺序保存到 `$WORK/images/01.jpg`、`02.jpg`…（图文笔记为全部图片，视频笔记为封面；`image_files` 给出实际路径）。
- 输出 JSON 关键字段：`note_type`（`image` 图文 / `video` 视频笔记）、`has_video`、`duration`（视频秒数）、`image_count`、`image_files`、`failed_images`、`warnings`。
- 页面要求登录或触发风控（`success: false`，`error` 含 403 / 461 / 300031 或「没有 `__INITIAL_STATE__`」）时，用 `--cookies <Netscape cookies.txt>` 或 `--cookie "a1=...; web_session=..."` 重试；仍失败就如实告诉用户「该笔记无法抓取（可能需要登录 / 被风控）」，不要凭标题编造正文。
- 图文笔记（`has_video: false`）**不需要**字幕、转写与抽帧，直接跳到步骤 6（逐张读图 + 写笔记）。
- 视频笔记（`has_video: true`）按视频流程：① `download.py --url ... --output "$WORK" --audio` 下载音频（直接从笔记数据里的视频流取数，`ffmpeg` 抽成 `<id>.m4a`；无 `ffmpeg` 时保留完整媒体流为 `.m4a` 并给 warning）→ 步骤 4 本地转写；② 需要画面时 `download.py --url ... --output "$WORK/video" --video` 下载视频（默认 720p，按短边，`--max-height` 可调；不依赖 yt-dlp）→ 步骤 5 抽帧；③ 正文 + 封面 + `transcript.txt` + 关键帧一起进步骤 6。小红书视频没有平台字幕，文字内容靠本地转写。

**雪球（图文）**

- 同一命令即可：`download.py` 识别 `xueqiu.com/<用户ID>/<帖子ID>` 后调用 `xueqiu_note.py`，解析帖子页里的 `window.SNOWMAN_STATUS`（完整正文与图片列表），写出 `<xq帖子ID>.info.json`，把 HTML 正文转纯文本（保留段落 / 列表 / 链接文字，去掉标签与 `&nbsp;`），并把全部图片（去掉 `!thumb.jpg` 等缩略后缀后按原顺序）保存到 `$WORK/images/`。
- 输出 JSON 关键字段：`content_type`（`status` 帖子 / `article` 长文）、`note_type`（`image` / `text`）、`char_count`、`image_count`、`image_files`、`failed_images`、`warnings`。
- 公开帖通常无需登录；页面要求登录或触发风控时用 `--cookie` / `--cookies` 传入雪球登录态；主页 / 个股页 / 行情页等其他雪球链接会返回「不是雪球图文帖链接」。
- 图文不走步骤 3–5，直接跳到步骤 6；请求 `--audio` / `--video` 会明确报错。

### 步骤 3：提取字幕文本（仅视频）

```bash
python scripts/extract_subtitles.py --input-dir "$WORK" --output "$WORK/transcript.txt" --timestamps
```

始终带 `--timestamps`，总结时才好核对时间点。返回的 JSON 里看 `coverage`（字幕末条时间 ÷ 视频时长）和 `char_count` 判断够不够用：

- `char_count` < 约 300 字符
- `coverage` < 0.6（短视频按比例判断，别只盯固定字符数；长视频里字幕只覆盖开头一段是典型信号）
- 时间戳上能看到成段空洞

命中任意一条即视为覆盖不足，走步骤 4。字幕覆盖良好且内容是访谈 / 播客 / 单人讲述时，可以跳过抽帧（无需在笔记里写「未抽帧」）。

### 步骤 4：补语音转写（仅视频；字幕缺失或覆盖不足时）

```bash
python scripts/download.py --url "VIDEO_URL" --output "$WORK" --audio
python scripts/run_local.py --input-dir "$WORK" --output "$WORK/transcript.txt" --model turbo --timestamps
```

**本地 Whisper 安装与配置（不依赖特定 agent）**

安装到独立 venv（固定 `faster-whisper==1.2.1`，不依赖 WorkBuddy 等 agent 自带的 Python）：

```bash
# Linux / macOS
python3 -m venv ~/venvs/whisper
~/venvs/whisper/bin/python -m pip install -U pip
~/venvs/whisper/bin/python -m pip install -r requirements-whisper.txt

# Windows（cmd；PowerShell 用 $env:USERPROFILE 代替 %USERPROFILE%）
python -m venv %USERPROFILE%\venvs\whisper
%USERPROFILE%\venvs\whisper\Scripts\python.exe -m pip install -U pip
%USERPROFILE%\venvs\whisper\Scripts\python.exe -m pip install -r requirements-whisper.txt
```

装好后运行 `python scripts/setup_check.py`：脚本会自动探测装有 `faster-whisper` 的解释器（`CONTENT_DIGEST_PYTHON` → 当前解释器 → `PATH` 上的 `python3` / `python` → 激活的 venv / conda → `~/venvs/*`、`~/.venvs/*`、`~/.virtualenvs/*`，Windows 另有 `<盘符>:/venvs/*`，如 `D:/venvs/whisper`），并把绝对路径写入 `<技能目录>/config.env` 的 `CONTENT_DIGEST_PYTHON`（首次运行输出 `[INIT]`，JSON `config_init.written: true`）。也可手工配置：复制 `config.example.env` 为 `config.env` 后编辑：

```dotenv
# Linux / macOS
CONTENT_DIGEST_PYTHON=/home/you/venvs/whisper/bin/python
# Windows
# CONTENT_DIGEST_PYTHON=D:/venvs/whisper/Scripts/python.exe
```

- 脚本启动时自动读取 `<技能目录>/config.env`；同名真实环境变量优先于 `config.env`；也可用 `CONTENT_DIGEST_CONFIG=/path/to/other.env` 指定其它配置文件（模板见 `config.example.env`）。
- 自动写入只在 `config.env` 没有有效 `CONTENT_DIGEST_PYTHON` 时发生（已有有效配置不覆盖；指向失效路径会自动更新）；`--init` 强制重新探测并覆盖，`--no-init` 只检查不写。
- 验证：`python scripts/setup_check.py` 应显示 `local_whisper_python`、`local_whisper_version`（`1.2.1`）与 `audio_transcribe_local: true`；之后直接运行上面的 `run_local.py` 即可，无需再设置环境变量。
- `requirements-whisper.txt` 固定 `faster-whisper==1.2.1`；脚本也兼容其它可用版本（批推理接口自动适配，失败时回落逐段）。可选 VAD 需要 `onnxruntime`，不装时自动关闭 VAD 重试，不影响转写。
- 模型首次使用从 HuggingFace 下载，缓存在 `HF_HOME` 或 `~/.cache/huggingface`；离线机器可复制已有缓存目录，并在 `config.env` 或环境变量里设置 `HF_HOME`。

- **转写只支持本地模型**：`faster-whisper`（推荐，不依赖系统 ffmpeg）或 `openai-whisper`（需系统 ffmpeg）。不需要任何 API key，也没有在线转写服务选项。
- `run_local.py` 自动挑一个装了 `faster-whisper` 的解释器（`CONTENT_DIGEST_PYTHON`（环境变量或 `config.env`）> 当前解释器 > `PATH` 上的 `python3` / `python` > 常见 venv 目录）并调用 `transcribe.py`；也可以直接调用 `python scripts/transcribe.py --input-dir "$WORK" --output "$WORK/transcript.txt" --timestamps`（用当前解释器）。
- 如果报缺依赖且 `setup_check.py` 的 `local_whisper_python` 为空，按上面的「本地 Whisper 安装与配置」安装后重跑 `python scripts/setup_check.py`（会自动写入 `config.env`），或手动在 `config.env` / `CONTENT_DIGEST_PYTHON` 指定已有解释器。
- 中文内容加 `--language zh` 提升准确率。模型体积与取舍：`tiny`≈75MB（快速预览，中文质量差）、`small`≈480MB（省显存，但 CPU 速度反而慢于 turbo）、`turbo`≈1.6GB（默认，质量最好，GPU float16 约 2–3GB 显存）。赶时间用 `turbo`；显存或内存吃紧才退 `small`。
- 模型已缓存到本地缓存目录（默认 `~/.cache/huggingface`，可用 `HF_HOME` 修改）时自动离线加载、跳过联网校验；未缓存才联网下载。网络受限时由使用方自行设置 `HF_ENDPOINT`（镜像）或代理，脚本不内置任何镜像地址。
- **默认 `--device auto`：有可用 CUDA 就用 GPU（优先 float16，不支持时退 int8 / default），初始化或推理失败会自动回落 CPU**；要强制指定用 `--device cuda` / `--device cpu`。回落后 stderr 会打印一行提示。Windows 下脚本会自动把 pip 安装的 `nvidia/*/bin`（cublas / cudnn / cuda_nvrtc）加入 DLL 搜索路径，避免因缺 `cublas64_12.dll` 误回落 CPU。
- **单条音频默认开批推理**：faster-whisper 用 `BatchedInferencePipeline` 把多个 30 秒窗口打包进 GPU（`--batch-size` 默认 8；传 `1` 关闭，逐段转写），长音频的 GPU 吞吐更高；版本过旧或批推理失败时自动回落逐段模式，无需改参数。另有两个速度旋钮：`--beam-size 1` 用贪心解码（默认 5；解码耗时约省 10%~25%，质量略降）；不传 `--timestamps` 时自动改用无时间戳解码（少生成时间戳 token，约省 5%~15%）。
- **多个视频可批量转写（共享单模型的多线程并发）**：先分别 `download.py --audio` 到各自的 `$WORK`，再把 `--input-dir` / `--output` 成对重复传给 `run_local.py`（聚合链接批量流程直接用 `batch_prepare.py` 输出的 `transcribe_jobs[]`，每项取 `input_dir` / `output` 拼成一对）。所有音频共用同一个已加载模型：不重复加载、显存不翻倍；GPU 推理由 CTranslate2 排队串行，线程只把一条音频的 CPU 预处理（解码 / VAD / 特征提取）与另一条音频的 GPU 推理重叠。默认 `--workers 0` 自动（GPU 下取上限 3；`1`=顺序；`2+`=指定线程数），上限 `min(3, CPU 核数, 音频数)`；CPU 推理、未检测到 CUDA 或初始化回落 CPU 时上限为 1；请求超限会自动限制并在 stderr 说明。实测（RTX 4050 6GB）：3×2 分钟 small 约快 8%，3×6 分钟 small 约快 11%，3×2 分钟 turbo 约快 6%——GPU 推理占大头，线程只能隐藏 CPU 预处理，故收益有限但不会变慢。例：
  `python scripts/run_local.py --input-dir ".content-digest/<id1>" --output ".content-digest/<id1>/transcript.txt" --input-dir ".content-digest/<id2>" --output ".content-digest/<id2>/transcript.txt" --model turbo --timestamps`
- 转写失败或结果为空时，明确告诉用户「该视频无法转写」，不要伪造转录内容。

### 步骤 5：判断是否抽帧（仅视频）

满足任一条件就做画面分析：

- 用户问画面、图表、屏幕文字、操作步骤，或点名要关键帧。
- 视频是课件 / 幻灯片、软件演示、编程教程、图表讲解、游戏流程、绘画或制作过程 —— 画面里常有旁白没说的信息。
- 字幕缺失且音频也拿不到，只能靠画面。

访谈、播客、纯口播且字幕充足时跳过，省时间（笔记无需写「未抽帧」）。**图文笔记（B站图文 / 小红书图文 / 雪球图文）不走这一步**：`images/` 里的每张图片都是素材，要逐张读取，不是抽样；小红书视频笔记按视频处理，需要画面时照常抽帧。

```bash
python scripts/download.py --url "VIDEO_URL" --output "$WORK/video" --video
python scripts/extract_frames.py --input "$WORK/video/<视频文件>" --output-dir "$WORK/frames" --max-frames 24
```

从 `download.py` 的 `video_files` 里取真实视频文件（排除 `.info.json`、字幕、音频）。

**默认是 `--strategy dual` 双轨抽样**：把时间轴切成 K 个格子，每格先放一个保底锚点（保证最坏空档有上界），余下预算按「格内变化最强」分配给场景变化点。这几个参数互相独立：

| 参数 | 管什么 | 怎么调 |
|---|---|---|
| `--coverage-share` | 覆盖：预算里留给保底锚点的比例 | 默认 0.5；想更密就调大，1.0 等价于纯均匀 |
| `--scene-threshold` | 召回：多少分算一次画面变化 | 课件 0.20–0.30，实拍 0.35–0.45；给 9 会退化成纯锚点 |
| `--max-gap` | 期望的最大空档秒数（可选） | 默认 0 按预算与 `--coverage-share` 自动；设定后格子吃满预算、不再分配场景点，预算不足时实际空档会大于设定值 |

`--max-frames` 是帧数上限，不是必然产出数：某个时段画面没变化时，该格就只有一个锚点。

旧行为仍可用 `--strategy uniform --interval 30` 复现（等间隔，不看画面内容）。**注意 `fps` 滤镜的均匀采样与内容无关，同一页停留久会吃满预算、短页可能零帧**，只在需要严格等距时使用。

脚本用 `ffprobe` 定时长、`fps`/`select` 滤镜取帧，并在 `frames.json` 里记录每帧的**实际**时间戳、触发原因（`anchor`/`scene`）与 `scene_score`，另附 `coverage`（头部、相邻帧、尾部的最大空档，以及空档均值）和 `warnings`。容器时长常大于最后一帧时刻，取不到帧时会自动往前退让并记录真实时间。

读 `frames.json`，逐张查看关键帧（用你的文件读取 / 视觉能力），把画面观察对齐到同一时间附近的字幕 / 转写片段。图表数值、界面文字这类细节不要凭缩略图猜；抽样帧撑不起结论时，明确写出覆盖限制（写进笔记「限制」行，如「关键帧 N 张（最大空档 X 秒）」）。当前模型读不了图片时，直说「未做画面分析」，不要假装看过。

### 步骤 6：写作

结合 `transcript.txt`、关键帧、图片、元信息（标题 / 时长 / UP 主或作者 / 发布日期 / 正文），按 `references/note_template.md`（唯一写作规范）完成：先按内容结构判普通笔记或 K 类，再选对应模板，遵守字数上限 / 单条目标与验收要求。若输入是已有笔记聚合（N:1）或增量更新，按「已有笔记聚合（N:1）与增量更新」与 `references/note_template.md`「笔记聚合（N:1）与增量更新」执行。要求：

- 类型判定看内容结构（主体是否为可独立检索的题目 / 知识点），不凭「课程」等标题或语速硬判；细则见 `references/note_template.md`。
- 明确区分「语音 / 字幕里说的」「画面里看到的」「正文 / 图片里写的」；标题照原文、只去话题标签，不改写。
- 来源写清平台、作者、发布日、链接；发布日期缺失而用整理日时明确标注「整理日」。
- 限制（字幕空洞、图片缺失、关键画面未核验、识别存疑）只在确有其事时写进「限制」行，不凭猜测补内容；自动字幕 / 机器转写涉及人名、术语、数字且不确定时写入限制。
- 长素材（转录超过 5 万字符）：按 `references/prompt_templates.md`「长素材处理」执行；K 类须先逐段列原文单元再写清单，不用分段摘要代替核对。
- 小红书（图文 / 视频）与 B站图文、雪球图文：封面 / 标题常夸张，正文、图片与画面才是内容；图片里的文字（截图、书摘、清单、表格）要读出来并入笔记；视频笔记以转写 + 关键帧为主；正文与图片 / 画面不一致时指出并注明依据。
- 普通笔记总字数上限计入摘要、可选要点、正文与行动，不计来源与限制说明；K 类默认直接进知识清单，有跨题规律才加「速览」。各项口径以 `references/note_template.md` 为准。
- 插图（可选）：只在图能让原文关系更容易看懂时才画轻量 Mermaid 插图，放在对应段落之后、每节最多 1 张；没有明确关系，或只是把段落换成几个色块，就不画也不留占位。规则、骨架与色板见 `references/note_template.md`「Mermaid 插图」。
- 写完按 `references/note_template.md`「验收要求」自检。

## 分析类型

- **笔记模式（默认）**：含普通笔记与知识密集型（K 类）两套模板；分类、字数与验收要求见 `references/note_template.md`（唯一写作规范）。
- **方法归纳**：写法差异见 `references/prompt_templates.md`。
- **问答模式**：直接给结论和依据，不套笔记模板；写法差异见 `references/prompt_templates.md`。
- **笔记聚合（N:1）与增量更新**：输入一份或一批本地笔记，输出一篇由 AI 自行起名的知识笔记（`./XX.md`）；或输入一篇成熟知识笔记 + 新笔记，增量并入成熟笔记（见「已有笔记聚合（N:1）与增量更新」）。
- **作品灵感笔记**：输入是内容作品（小说 / 电影 / 剧集 / 动画 / 漫画）时走下方「内容作品灵感笔记（D00–D15）」，不套用上面三条知识笔记分析类型。

## 内容作品灵感笔记（D00–D15）

用户要拆的是**作品本身**（小说 / 电影 / 剧集 / 动画 / 漫画）的写法与可迁移经验时走本节；**默认只交付一篇 D00–D15 灵感笔记**，不把剧情复述或填满模板当作成果。模板、写法与四条验收以 `references/work_note_template.md` 为准；本节只写流程、取证与产物约束，不重复模板正文。

### 底线

1. **没通读不动笔**：用户给了原始素材，就把所给范围读完再拆；读不完就写清「已读哪些、未读哪些及原因」。
2. **不写没依据的话**：事实、主创说法、分析推断分开写；数据与读者反馈不伪造，缺就写「未获取」。
3. **笔记正文不标「第 XX 章」「约 12:30」**：定位记到底稿、章卡或文末一行，正文用人物、事件、名场面指位。
4. **不照搬原作**：D15 只迁移结构与功能，不用原作人名、专名、标志性场景或台词。
5. **不擅自外传**：产物默认本地保存，不上传、不发布；沿用用户声明的个人研究测试边界。

### 拆解维度（D00–D15）

| 层 | 编号 | 维度 | 核心产出 |
|---|---|---|---|
| 定位层 | D00 | 元信息与平台坐标 | 作品身份、类型坐标、版本差异、数据与拆解边界 |
| 定位层 | D01 | 核心卖点与读者承诺 | 一句话卖点、承诺清单、兑现节点、差异点 |
| 世界与意义层 | D02 | 世界观与背景设定 | 规则与执行者、势力与资源、历史债务、故事发动机 |
| 世界与意义层 | D03 | 核心主题与哲学表达 | 中心命题、价值排序、主题载体、两难（不代作者立论） |
| 人物与关系层 | D04 | 人物设定与成长弧线 | 欲望／缺陷、选择链、弧线类型、镜像与反例 |
| 人物与关系层 | D05 | 关系网、阵营与反派体系 | 关系边与变化、阵营利益、反派梯及规则更替 |
| 结构层 | D06 | 主线与支线结构 | 主问题、卷结构、因果节拍、卷间衔接、支线回收 |
| 结构层 | D07 | 开篇与黄金三章 | 开篇承诺、首次回报节点、流失风险与适用读者 |
| 结构层 | D08 | 升级 / 地图 / 副本的连载引擎（含金手指） | 金手指获取／变现／代价、核心循环、升级梯、地图与单元 |
| 体验层 | D09 | 情节节奏与爽点设计 | 铺垫—阻力—回报、爽点类型轮换、回报后的代价 |
| 体验层 | D10 | 冲突、悬念与信息差 | 冲突梯、章／卷／全书三级悬念、伏笔埋点与收线 |
| 体验层 | D11 | 情绪调动与读者期待管理 | 情绪曲线、疑问链的提出与满足、期待风险 |
| 表达层 | D12 | 叙事视角与文笔风格 | 人称与限知程度、视角切换用途、文体抽样数据 |
| 表达层 | D13 | 章节级写作技术 | 章名与篇幅、开头与章末钩子、转折／对话／转场 |
| 迭代层 | D14 | 数据反馈与读者批评 | 可核数据、定性口碑与争议点、归因边界 |
| 迭代层 | D15 | 套路库存与原创转化 | 可试写法、换皮测试、适用场景与失效条件 |

### 输入与分流（内容作品）

- 从上下文确认作品、媒介、版本或季集、拆解范围和可用材料；沿用已明确的剧透与使用边界。只追问会影响归属、结论或材料可得性的缺项。
- **完整笔记（默认）**：正文依次保留 D00–D15。有原始素材先通读所给范围（工作流程 1）；未覆盖和不适合的节只标状态，不强行填满。
- **专项或问答**：只交付所问的维度或答案，注明实际覆盖；不套十六节，不捆绑附件。

### 工作流程（内容作品）

1. **定版本与范围**
   - 锁定作品、媒介、版本（原作与改编分别记，不互相替证）与目标问题。
   - **给了原始素材（原文、章节、字幕、正文文件等）：先读完所给全部范围**，不做抽样、不用检索代替通读；超出单次上下文就分批读到底（读法见下节）。
   - 只有未给原始素材、只能靠公开资料时，才按 `references/work_guides.md`「二、媒介差异、抽样与影视转译」§2.1／2.2 分层抽样。
   - 记下实际读到的章、集、场；不把目录覆盖当作正文覆盖。
2. **找信息源**：按下面的优先级取料；先取最能检验当前判断的那一件；只给作品名时先查可核验的公开资料，冷门或材料不足时列出缺口，请用户补相关章节、字幕、片段或合法链接；拿不到就把结论限在材料撑得住的范围，不猜细节。没看画面不分析剪辑、表演。
3. **按十六维提炼**：用 `references/work_framework.md` 查漏。每条发现只归最相关的一维，写「作品做了什么、为何可能有效、在什么条件下才成立」；作品事实、主创说法、分析推断、迁移建议分开写。**定位（章、集、场、时间码）记在底稿或章卡里，不写进笔记正文。**
4. **收成可试的写法**：只把值得复用的机制收进 D15，写清适用场景、具体动作、失效条件与换皮后剩下的机制；不重述前文桥段，不凑条目或变体。
5. **验收交付**：按 `references/work_note_template.md` 四条验收逐项核对——结构、证据、分量、可用性；删除套话与重复摘要；笔记与底稿如有出入，以核实后的事实为准。交付路径与命名见下节。

### 信息源优先级（内容作品）

| 级 | 来源 | 用法与限制 |
|---|---|---|
| 一级 | 用户提供的原始素材（正文、字幕、剧本、逐章／逐集记录） | 唯一可称「已读全文」的依据；读完再写 |
| 二级 | 官方与主创（作品页、出版方页、主创访谈、官方设定集） | 说法可直接引用，但主创意愿不等于成片效果 |
| 三级 | 权威资料库（书目库、剧集库、评分站条目、百科词条） | 核对身份、版本、年份、集数、卷章数；字段冲突时以作品页为准 |
| 四级 | 二手汇编（长评、剧情梗概、考据帖） | 只作线索与旁证；多处同源转抄按「一簇」计，不叠加成多源 |
| 五级 | 论坛、弹幕、社区讨论 | 只用于「读者批评」的定性线索，注明出处、日期与样本量级 |

- 冷门缺料：先列「已知／未知」，再按 `references/work_guides.md`「二、媒介差异、抽样与影视转译」§7 开索取单（要什么、为什么缺、拿到后补哪几维）。
- 影视改编若指原作：原作与改编分别标层，不拿原作情节替改编画面作证。

### 长文通读工作法

- 分批导出到 `<作品名>-<作者/导演>/reading/batches/`（每批 20–50 章／集），每批读完写一份 `cards_*.json`（每条 `idx`／`title`／一句要点），再更新 `state.json`（`last_idx`、`total`、`done_batches`）。
- **通读未完只报进度**（已读章数、字数占比、下一批范围），不写最终笔记；用户要求中途看稿时，须在 D00 与边界注明「未通读、只到第 X 章」。
- 卡确实没写就如实记缺口，不补造；未落卡的段落不在笔记里引用其细节。

### 产出（内容作品）

默认交付 `<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`：**输出文件夹与笔记文件同名**（`<作品名>-<作者/导演>/` 内放笔记、底稿、章卡与 `reading/` 等），如 `死人经-冰临神下/死人经-冰临神下.md`、`权力的游戏-大卫·贝尼奥夫与D·B·威斯/权力的游戏-大卫·贝尼奥夫与D·B·威斯.md`。用户指定目录时，在其下建同名文件夹存放（用户指定具体文件路径时以用户为准）。文首标题同题（`# 《死人经》-冰临神下`）；影视写导演，多导演以「、」分隔。

- 不另生成结构化报告、知识卡、评分、JSON 知识包或原创迁移单；用户只要专项或问答时按「输入与分流」交付所问维度。
- 笔记与底稿的事实、数字与来源要一致；引文按必要最短，单条不超过 30 字。

### 常见失败模式（内容作品）

- **用剧情复述代替机制**：把「发生了什么」写满一节，却答不出「为什么有效」。
- **十六节平均用力**：每节一小段凑齐，看不出哪一维是这部作品的发动机。
- **把宣发语当承诺**：摘了简介里的形容词，没有兑现节点。
- **编读者反馈**：拿个人观感冒充数据，或把一两条短评写成「口碑普遍认为」。
- **把提示写成栏目**：把模板尖括号逐条改写成小标题或列表，读起来像填表。
- **凭片段下全书结论**：只读了几章或几条检索命中，就断言「全书结构是……」。

### 按需读取（内容作品）

- [十六维框架](references/work_framework.md)：各维度的定义、应提取的信息、判断价值与常用切口。
- [类型语境、媒介取证与证据边界](references/work_guides.md)：类型 / 受众 / 平台判断（「一」）；媒介差异、抽样、影视转译与取证（「二」）；证据分级、引用规则、原创边界与换皮测试、常见失败模式与合规（「三」）。

## 保存笔记（内容知识笔记）

分析完成后，把笔记写成 Markdown，保存到**当前工作目录**下：

```
./<UP 主或作者昵称>/<yyyymmdd>-<标题简述>.md
```

- **目录名**：`uploader`（B站 UP 主 / 小红书博主 / 雪球用户昵称）；只保留字母数字（含中文）与连字符，空则 `未知作者`。
- **文件名**：`yyyymmdd-标题简述.md`。`yyyymmdd` 取内容**发布日期**（`*.info.json` 的 `upload_date`）；解析不到时用整理当天，并在「来源」的日期后注明「（整理日）」。标题简述去掉话题标签与标点，**保留完整标题、不截断**。
- **笔记聚合（N:1）与增量更新的输出路径**：新建聚合输出 `./XX.md`（`XX` 由 AI 按内容主题自行起名；用户指定名称或位置优先；同名已存在先确认或换名）；增量更新默认写回成熟笔记原路径（用户要求另存时，新文件名由 AI 自行起名或按用户指定）。
- 用脚本算路径并检查同名冲突（不会写文件内容）：

```bash
# --info-json 用步骤 2 下载输出里的 info_json 路径（B站视频为 <id>_p1.info.json；B站图文 / 小红书 / 雪球为 <id>.info.json，ID 形如 cv<id>、opus<id>、<笔记ID>、xq<帖子ID>）
python scripts/note_path.py --info-json "$WORK/BV1xx411c7BF_p1.info.json" --base-dir .
```

  输出 JSON 的 `path` 即目标路径，`date_source` 为 `publish` / `digest`。若 `collision: true`（同名文件已存在）：同一篇重跑可直接覆盖；不确定是否为同一篇时先问用户，或用 `alternative_path`（`…-2.md`）。
- 用户指定了位置就用用户的。写完后用你的文件输出能力把该文件呈现给用户。

## 输出文件（内容知识笔记）

`$WORK/` 下可能包含：

| 文件 | 说明 |
|---|---|
| `*.info.json` | 元信息（标题、时长 / 发布时间、UP 主 / 作者、简介、标签等） |
| `*.srt` / `*.vtt` | 字幕（视频） |
| `*.m4a` / `*.webm` | 音频（转写用） |
| `transcript.txt` | 最终文本（带时间戳；批量流程里字幕文本与转写输出同名，转写会覆盖） |
| `video/` | 需要画面分析时下载的视频 |
| `frames/` | 关键帧 + `frames.json` 时间索引 |
| `images/` | 图文笔记的图片（B站图文 / 小红书 / 雪球，`01.jpg`、`02.jpg`…；视频笔记的封面也在其中） |

## 降级矩阵（内容知识笔记）

| 缺失 / 失败 | 处理 |
|---|---|
| 没有字幕 | 下音频跑本地 Whisper（`run_local.py`）；仍失败如实告知，不伪造 |
| 缺 `ffmpeg` | 字幕照常拿（保留 vtt）；`bestaudio` 仍能下音频，faster-whisper 仍能转写；小红书视频音频降级保存完整媒体流为 `.m4a`（可转写）；只有抽帧、srt 转换不可用 |
| 缺 `ffprobe` | 抽帧前算不出时长，脚本会直接报错；改用 `--interval` 固定间隔或提示装 ffmpeg |
| B站要先登录 | 加 `--cookies-from-browser chrome`；仍失败则提示用户导出 cookies 文件并用 `--cookies` 传入 |
| UP 主投稿列表返回 `-352` / HTTP `412` | 触发 B站风控：不要连续重试；加 `--cookies-from-browser chrome`（或 `--cookies` / `--cookie`）用登录态重试；可用 `scripts/login_check.py --cookies <cookies.txt> --test-space <mid>` 一次导入 cookies、校验登录态并实测投稿接口；仍失败如实告知，改用该 UP 主的合集 / 系列链接或逐个粘贴视频链接 |
| 输入的是 UP 主空间 / 合集 / 系列链接 | 先 `expand_links.py` 展开（或直接 `batch_prepare.py --url` 展开并并发准备素材）；`download.py` 遇到聚合链接会报错并提示 |
| 批量准备里个别视频失败 | `batch_prepare.py` 的 `videos[].error` 给出原因，其余视频照常继续；失败项按单个视频流程重试（补 cookies / 换网络），仍失败如实告知 |
| 视频无法下载 | 校验 URL；提示更新 `yt-dlp`（`pip install -U yt-dlp`） |
| 非支持平台的链接（B站 / 小红书 / 雪球以外） | `download.py` 返回「不支持的链接」；告诉用户当前只支持 B站（视频 / 图文 / 聚合链接）、小红书（图文 / 视频）与雪球（图文），不要尝试绕过 |
| B站图文专栏接口返回 `-352` / HTTP `412` | 触发风控：不要连续重试；用 `--cookies assets/cookies/bilibili.txt`（或 `--cookie "SESSDATA=..."`）重试，或 `login_check.py --login` 扫码导出；仍失败如实告知 |
| 雪球页面没有 `SNOWMAN_STATUS` | 帖子可能已删除、仅登录可见或页面结构变化：确认链接可在浏览器打开，必要时用 `--cookie` / `--cookies` 重试；仍失败如实告知 |
| 小红书页面要登录 / 触发风控 | `--cookie "…"` 或 `--cookies <cookies.txt>` 重试；仍失败如实告知「无法抓取（需要登录 / 被风控）」 |
| 图文笔记请求 `--audio` / `--video`（小红书图文 / B站图文 / 雪球图文） | 脚本会报「…没有音频/视频」；改用默认模式抓正文与图片 |
| 小红书部分图片下载失败 | 输出 JSON 的 `failed_images` / `warnings` 会列出；在笔记「限制」行写「N 张中 M 张失败」，并检查是否缺关键信息 |
| 转写报缺依赖 | 运行 `python scripts/setup_check.py`（首次运行自动探测并写入 `config.env`），或按 `requirements-whisper.txt` 安装 faster-whisper，或手动用 `CONTENT_DIGEST_PYTHON` 指定已有环境 |
| GPU 初始化 / 推理失败 | 自动回落 CPU 重试，无需改参数；仍失败再查 cuDNN / cuBLAS |
| 笔记聚合时 PDF 无文本层 / 旧版 .doc 无法解析 | 如实写入「限制」或告知用户；旧版 .doc 另存为 .docx / .pdf / .md；扫描 PDF 需 OCR / 视觉读图，不编造 |

细节排障见 `references/platform_notes.md`。

## 清理

分析完成、笔记已保存后删掉临时目录：

```bash
rm -rf "$WORK"   # 先确认 $WORK 确为 .content-digest/ 下的临时目录
```

- **临时文件一律放在 `.content-digest/` 下**：脚本重定向输出（如 `expand_links.py > .content-digest/links.json`）、筛选后的子集清单（如 `.content-digest/links7.json`）、重定向产生的 `*.err` 等中间产物都写进该目录；**禁止在工作目录根下创建任何中间文件**（含隐藏文件、临时 JSON / 清单 / 错误输出）。
- 清理时除了 `rm -rf "$WORK"`，还要确认没有遗留的中间文件：如 `.content-digest/links.json`、`*.err`，以及误写在根目录的 `links.json` 等，一并删除；交付完成后 `.content-digest/` 整个目录都不应留下。
- **交付前自查**：工作目录根下不应出现脚本重定向产生的隐藏文件或 JSON 临时文件。

用户明确说要保留素材（音频、帧、图片、字幕原文件）时不要删。保存到 `<UP 主或作者>/` 下的知识笔记文件不是临时产物，永远不删；作品灵感笔记及其同名文件夹（`<作品名>-<作者/导演>/` 或用户指定目录）同样是交付物 / 工作底稿，清理前先确认用户是否需要保留。

## 示例

- 「帮我归纳这个 B站教程的方法 https://www.bilibili.com/video/BVxxxxx」
- 「把这个 UP 主合集里的视频都整理成笔记 https://space.bilibili.com/xxxx/lists/xxxx?type=season」
- 「把这篇 B站专栏整理成笔记 https://www.bilibili.com/read/cv12345678」
- 「把这个 B站图文动态整理成笔记 https://www.bilibili.com/opus/1234567890123456789」
- 「把这篇小红书整理成笔记 https://www.xiaohongshu.com/explore/xxxxxxxx」
- 「把这条小红书视频整理成笔记 https://www.xiaohongshu.com/explore/xxxxxxxx」
- 「把这篇雪球帖子整理成笔记 https://xueqiu.com/1234567890/234567890」
- 「视频里演示了哪几步操作？[URL]」
- 「把这部小说整理成以后能翻出来用的灵感笔记。」（→ 作品灵感笔记）
- 「只拆这部剧开篇的信息差，注明你看到的材料。」
- 「没有原文，只有公开资料，也给我一篇能用的笔记。」
