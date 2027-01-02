# content-digest：把内容整理成知识笔记与作品灵感笔记

简体中文 | [English](README_EN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/format-Agent%20Skills-blue.svg)](https://agentskills.io/specification)

两条主线：把 B站视频 / 图文、小红书图文 / 视频与雪球图文整理成**精炼、好查、可反复阅读**的内容知识笔记（存为 `<作者>/<yyyymmdd>-<标题简述>.md`）；以及从小说 / 电影 / 剧集 / 动画 / 漫画中拆解出可迁移写法的**内容作品灵感笔记**（保存在同名文件夹 `<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`，D00–D15 十六节）。

`content-digest` 作为独立可移植技能维护：不绑定特定 agent 或私有配置，不内置路径占位符、虚拟环境或镜像地址，核心流程仅需通用 Python 工具链（`yt-dlp`、`ffmpeg` 等按需安装）。放入目标 agent 的技能目录即可使用。

## 能力

**输入**
- **B站**：视频、专栏 / 图文动态（`read/cv…`、`opus/…`）；UP 主投稿 / 合集 / 系列 / 总览等聚合链接先展开为视频列表（可按发布时间排序、按数量截取），再并发抓取。
- **小红书**：图文笔记抓正文、作者、发布日期、标签与全部图片（按原顺序）；视频笔记抓正文与封面，并可直接下载视频 / 音频（音频转写、抽帧）。
- **雪球**：图文帖抓标题、正文（HTML 转纯文本）、作者、发布日期与全部图片（按原顺序）。
- **本地笔记（N:1 聚合 / 增量更新）**：一份或一批 markdown / txt / html / docx / pdf 文件（旧版 .doc 需先转换），用 `scripts/ingest_notes.py` 抽取后合并为一篇由 AI 自行起名的知识笔记（`./XX.md`，按情况决定是否压缩）；也可用 `--base` 把新笔记增量并入一篇成熟知识笔记。
- **内容作品（作品灵感笔记）**：小说 / 电影 / 剧集 / 动画 / 漫画；给作品名、原始素材（正文 / 字幕 / 章节等）或公开资料，按 D00–D15 十六维拆解并提炼可迁移的创作写法（不依赖抓取脚本）。
- 其他平台不支持。

**处理（视频）**
- **字幕与转写**：官方字幕 → 平台自动字幕 → 本地 Whisper 转写；转写仅支持本地 `faster-whisper`（推荐）或 `openai-whisper`，不调用在线 API，支持多视频共享同一模型批量转写。
- **关键帧**：均匀锚点 + 场景变化双轨抽帧，附时间戳与最大空档，用于图表、代码、操作步骤等画面分析。

**产出**
- **知识笔记**：按统一写作规范（见下节）产出 Markdown 笔记；关系清晰处可按规范配 Mermaid 插图，每节最多 1 张。
- **作品灵感笔记**：默认只交付一篇 D00–D15 灵感笔记（输出文件夹与文件同名：`<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`），不另产结构化附件。

### 笔记规范速览

**内容知识笔记**的完整写作规范（普通 / K 类两套模板、分类、字数上限、Mermaid 插图与验收）见 [`references/note_template.md`](references/note_template.md)（唯一来源）；下面只摘录普通模板、四档上限、命名与 K 类要点。**内容作品灵感笔记**使用另一份模板与验收，见下文「作品灵感笔记（D00–D15）」。

```markdown
# <原标题（去话题标签，不改写）>

> <摘要：判断句，≤60 字，带对象或条件>

## 01 <主题词>
<按主题展开：一段一论点，按需取节，不按时间流水账，不复述结论>

---

**来源**：<平台> · <作者> · <YYYY-MM-DD 发布日> · <链接>
**依据**：<按需：实际用到的素材，如官方字幕 / 自动字幕 / Whisper 转写 / 关键帧 N 张 / 图片 N 张；没有可省>
**限制**：<仅确有其事时写：字幕空洞、图片缺失、关键画面未核验、识别存疑；没有就删掉整行>
```

| 体量 | 默认总字数上限 |
|---|---|
| 视频 ≤5 分钟 / 图文 1–3 图 | 550 字 |
| 视频 >5 且 ≤20 分钟 / 图文 4–9 图 | 900 字 |
| 视频 >20 且 ≤60 分钟 / 图文 10–18 图 | 1250 字 |
| 视频 >60 分钟 / 图文 >18 图 | 1600 字 |

- 上限计入摘要、可选要点、正文与行动；来源与限制说明不计入。
- 档位仅由体量决定；恰好 5 / 20 / 60 分钟归入「≤」一侧档位（即字数较少的一档）。

**文件名**：`yyyymmdd` 取内容发布日期（`upload_date` / 小红书发布时间），缺失时退回整理当天并在「来源」的日期后注明「（整理日）」；标题简述去掉话题标签与标点，**保留完整标题、不截断**；同一作者同日多条用各自标题区分。

**知识密集型（K 类）**：仅当主体为可独立检索的题目或知识点（条目间无先后依赖）时使用；只看内容结构，不凭「课程」等标题或语速硬判。
- 默认直接进知识清单；只有确实存在跨题规律时才加「速览」。
- 全篇不限字数，单条目标 ≤200 字。
- 覆盖核对写「原文可辨认 M 个单元，已覆盖 C 个；缺项及原因：…」；M 按原文独立单元计，不能用输出条数代替。

**Mermaid 插图（可选）**：只在关系清晰、确实更易看懂时画，每节最多 1 张；没有明确关系就不画，也不留占位。

**笔记聚合（N:1）与增量更新**：一份或一批本地笔记（md / txt / html / docx / pdf）用 `scripts/ingest_notes.py` 抽取后合并为一篇由 AI 自行起名的知识笔记（`./XX.md`）；是否压缩按用户要求、来源重叠度与篇幅决定（保留为主时不删关键知识点，压缩时只删铺垫、重复表述与次要例子）；也可加 `--base <成熟笔记>` 把新笔记增量并入成熟知识笔记（保留原结构，来源编号顺延）。规则见 `references/note_template.md`「笔记聚合（N:1）与增量更新」。

**作品灵感笔记（D00–D15）**：小说 / 电影 / 剧集 / 动画 / 漫画走 [`references/work_note_template.md`](references/work_note_template.md)：默认只交付一篇 `# 《作品名》-作者/导演` + 十六节（D00 元信息、D01 卖点承诺、D02 世界观、D03 主题、D04 人物弧线、D05 关系与反派、D06 主线结构、D07 开篇、D08 连载引擎、D09 节奏爽点、D10 冲突悬念、D11 情绪期待、D12 视角文笔、D13 章节技术、D14 数据反馈、D15 套路迁移）+ 来源与边界；不做剧情复述，正文不标章节号 / 时间码，不套知识笔记字数上限。输出到与之同名的文件夹：`<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`（底稿、章卡、`reading/` 也放同一文件夹；用户指定目录时放其同名子文件夹）。默认只交付这一篇，不另产结构化报告、知识卡、评分、JSON 知识包或迁移单。

## 安装

遵循 [Agent Skills 规范](https://agentskills.io/specification)：仓库根目录即技能目录，`SKILL.md` 的 `name: content-digest` 须与安装目录名一致。仓库名为 `content-digest-skill`，安装目录请命名为 `content-digest`：

```bash
# 方式 1：git clone（推荐，便于 git pull --ff-only 更新）
git clone https://github.com/HIROBOT2002/content-digest-skill.git ~/.workbuddy/skills/content-digest

# 未指定目录时得到 content-digest-skill/，重命名后移入技能目录即可：
#   mv content-digest-skill ~/.workbuddy/skills/content-digest

# 其他 agent 的技能目录（按目标约定替换路径）：
#   Claude Code 用户级：~/.claude/skills/content-digest
#   项目级：            <项目>/.claude/skills/content-digest 或 <项目>/.agents/skills/content-digest

# 方式 2：下载 ZIP 解压到技能目录，确保最终路径为 <技能目录>/content-digest/SKILL.md
```

安装后自查：

```bash
python ~/.workbuddy/skills/content-digest/scripts/setup_check.py
python ~/.workbuddy/skills/content-digest/tests/smoke_test.py
```

> 新增技能后需重新加载 agent 会话（或重启）。升级：`git -C ~/.workbuddy/skills/content-digest pull --ff-only`。

## 依赖

- 必需：Python 3.9+
- 按需：`yt-dlp`（仅 B站视频；图文与小红书视频不需要）、`ffmpeg` / `ffprobe`（推荐，用于抽音频、抽帧、小红书视频抽音频、字幕转 srt）
- 可选：`faster-whisper==1.2.1`（本地转写，推荐；见 [`requirements-whisper.txt`](requirements-whisper.txt)）或 `openai-whisper`（需系统 ffmpeg）
- 可选：`playwright`（仅 `login_check.py --login` 自动导出浏览器登录态用；`pip install playwright`，驱动系统已装 Edge / Chrome，无需 `playwright install`）
- 按需（仅笔记聚合的 PDF）：`pdftotext`（poppler）或 Python 包 `pypdf` / `PyMuPDF` / `pdfplumber` / `pdfminer` 任一；扫描版 PDF 无文本层需 OCR / 视觉识别

```bash
pip install -U yt-dlp
# 本地转写 faster-whisper：按下面「本地 Whisper 安装与配置」在独立 venv 中安装 requirements-whisper.txt
# ffmpeg / ffprobe 用系统包管理器安装，或下载静态包并加入 PATH
# （也可用 CONTENT_DIGEST_FFMPEG_DIR 指定其所在目录）
```

> 若 `faster-whisper` 报 `open() got an unexpected keyword argument 'metadata_errors'`，是 PyAV 版本过新所致，降级即可：`pip install "av==15.1.0"`。

装完自查：`python scripts/setup_check.py`（首次运行会自动探测 Python 解释器并写入 `config.env`）。

### 本地 Whisper 安装与配置（与 agent 无关）

1. 用独立 venv 安装固定版本（不依赖 WorkBuddy 等 agent 自带的 Python）：
   - Linux / macOS：`python3 -m venv ~/venvs/whisper && ~/venvs/whisper/bin/python -m pip install -r requirements-whisper.txt`
   - Windows：`python -m venv %USERPROFILE%\venvs\whisper`，再运行 `%USERPROFILE%\venvs\whisper\Scripts\python.exe -m pip install -r requirements-whisper.txt`（PowerShell 用 `$env:USERPROFILE`）
2. 运行 `python scripts/setup_check.py`：首次运行会自动探测装有 `faster-whisper` 的解释器（`CONTENT_DIGEST_PYTHON` → 当前解释器 → `PATH` 上的 `python3` / `python` → 激活的 venv / conda → 常见 venv 目录 `~/venvs/*`、`~/.venvs/*`、`~/.virtualenvs/*`，Windows 另有 `<盘符>:/venvs/*`，如 `D:/venvs/whisper`），并把绝对路径写入技能目录 `config.env` 的 `CONTENT_DIGEST_PYTHON`（文件不存在则新建；已有有效配置不覆盖，失效路径自动更新；`--init` 强制重新探测写入，`--no-init` 只检查不写）。也可手工复制 `config.example.env` 为 `config.env` 后编辑；真实环境变量优先于 `config.env`；`CONTENT_DIGEST_CONFIG` 可指向其它配置文件。
3. 确认输出里的 `config_init`（`written` / `action` / `file` / `value`）以及 `local_whisper_python`、`local_whisper_version`（`1.2.1`）与 `audio_transcribe_local: true`；之后 `scripts/run_local.py` 会自动使用该解释器，模型首次使用自动下载或读取 `HF_HOME` 缓存。

> `requirements-whisper.txt` 固定 `faster-whisper==1.2.1`；可选 VAD 需要 `onnxruntime`（不装时自动关闭 VAD 重试）。

## 环境变量与目标环境

项目不含任何私有配置；配置文件模板见 `config.example.env`（复制为技能目录下 `config.env` 即生效，环境变量优先于 `config.env`），Cookies 通过命令行参数传入，工具映射与写权限属于目标环境约定：

### 环境变量

| 配置项 | 要求 | 说明 |
|---|---|---|
| `CONTENT_DIGEST_PYTHON` | 可选 | 装有 `faster-whisper` 的解释器绝对路径；写在技能目录 `config.env`（或 `CONTENT_DIGEST_CONFIG` 指向的文件）或真实环境变量中（环境变量优先）；不设时 `setup_check.py` 首次运行会自动探测并写入 `<技能目录>/config.env`（`--init` 强制刷新，`--no-init` 只检查）；`run_local.py` 与 `setup_check.py` 都会读取 |
| `CONTENT_DIGEST_FFMPEG_DIR` | 可选 | `ffmpeg` / `ffprobe` 不在 `PATH` 时指定其所在目录 |
| `HTTPS_PROXY` / `HTTP_PROXY` | 可选 | 访问 B站 / 小红书 / 雪球受限时由运行环境提供，`yt-dlp` 与脚本均读取 |
| `HF_ENDPOINT` / `HF_HOME` | 可选 | 模型镜像与缓存目录，由使用方设置（不内置镜像）；已缓存时自动离线加载 |
| `WHISPER_DISABLE_VAD=1` | 可选 | 强制关闭 VAD（默认开启；VAD 滤掉全部语音或 onnxruntime 不可用时自动关闭重试） |

### 其他运行约定

| 约定 | 要求 | 说明 |
|---|---|---|
| Cookies（B站 / 小红书 / 雪球） | 仅登录 / 受限内容需要 | B站：`--cookies-from-browser <browser>` 或 `--cookies <path>`（`expand_links.py` 与 B站图文也支持 `--cookie "SESSDATA=..."`；`login_check.py` 支持 `--login` 扫码导出或导入扩展 cookies.txt / JSON，并校验登录态、实测投稿列表接口）；小红书：`--cookie "a1=...; web_session=..."` 或 `--cookies <cookies.txt>`；雪球：`--cookie "xq_a_token=..."` 或 `--cookies <cookies.txt>`（公开帖通常不需要）。属敏感凭据，勿提交（`.gitignore` 已忽略 `assets/cookies/`） |
| 工具映射 | 目标 agent 适配 | 「查看关键帧 / 读图 / 展示文件」由目标 agent 的文件读取、多模态读图与输出能力完成；读不了图时明确说明 |
| 工作区写权限 | 目标环境允许 | 临时文件写 `.content-digest/<内容ID>/`，笔记写 `./<UP 主或作者>/<yyyymmdd>-<标题简述>.md`，本地笔记 N:1 写 `./XX.md`（`XX` 由 AI 自行起名），作品灵感笔记写 `./<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`（文件夹与文件同名；均相对当前工作目录） |

文档以 `python` 为例（只有 `python3` 的环境自行替换）；frontmatter 仅保留 `name` / `description`，目标 agent 可自行追加字段。

## 用法

在支持 skill 的 agent 中给出链接和需求，Agent 会按 `SKILL.md` 执行：

```
帮我归纳这个 B站教程的方法 https://www.bilibili.com/video/BVxxxxx
把这个 UP 主合集里的视频都整理成笔记 https://space.bilibili.com/xxxx/lists/xxxx?type=season
把这篇 B站专栏整理成笔记 https://www.bilibili.com/read/cvxxxx
把这条小红书视频整理成笔记 https://www.xiaohongshu.com/explore/xxxxxxxx
把这篇雪球帖子整理成笔记 https://xueqiu.com/xxxx/xxxx
把这部小说整理成以后能翻出来用的灵感笔记：《死人经》
只拆这部剧开篇的信息差，注明你看到的材料
这个视频讲了什么？[URL]
```

## 手动调用（调试用）

### A. 单视频（下载 → 提取字幕 → 转写 → 抽帧）

```bash
# A1 视频：只拿字幕 + 元信息
python scripts/download.py --url "URL" --output ".content-digest/BVxxxx"

# A2 提文本（带时间戳，返回覆盖率）
python scripts/extract_subtitles.py --input-dir ".content-digest/BVxxxx" \
  --output ".content-digest/BVxxxx/transcript.txt" --timestamps

# A3 字幕不够时补本地转写（自动找 faster-whisper 解释器；默认批推理 --batch-size 8；--beam-size 1 更快）
python scripts/download.py --url "URL" --output ".content-digest/BVxxxx" --audio
python scripts/run_local.py --input-dir ".content-digest/BVxxxx" \
  --output ".content-digest/BVxxxx/transcript.txt" --model turbo --timestamps --language zh

# A4 需要看画面时抽帧（默认 dual：锚点保底 + 场景变化点）
python scripts/download.py --url "URL" --output ".content-digest/BVxxxx/video" --video
python scripts/extract_frames.py --input "<视频文件>" \
  --output-dir ".content-digest/BVxxxx/frames" --max-frames 24
```

### B. 聚合链接批量（展开 → 并发准备 → 批量转写）

```bash
# B1 展开 B站 UP 主 / 合集 / 系列 / 总览链接为视频列表（--order asc|desc，--limit N；投稿列表被风控时加 --cookies-from-browser chrome）
python scripts/expand_links.py --url "https://space.bilibili.com/<mid>/lists/<id>?type=season"

# B2 批量并发准备：展开 → 抓字幕 / 提取文本 / 下载音频 → transcribe_jobs（--workers 默认 3，上限 8）
python scripts/batch_prepare.py --url "https://space.bilibili.com/<mid>/lists/<id>?type=season" --limit 5
#     也可接 expand_links.py 的输出：python scripts/batch_prepare.py --links .content-digest/links.json

# B2b（可选）投稿列表被风控时：导入 B站 cookies → 校验登录态 → 实测投稿列表接口（默认读 assets/cookies/bilibili.txt；--login 自动扫码导出）
python scripts/login_check.py --cookies "cookies.txt" --test-space 517327498

# B3 多个视频批量转写：--input-dir/--output 成对重复；共享模型并发（--workers 默认 0=自动，GPU 上限 3 线程）；参数可直接取 batch_prepare.py 的 transcribe_jobs[]
python scripts/run_local.py --input-dir ".content-digest/A" --output ".content-digest/A/transcript.txt" \
  --input-dir ".content-digest/B" --output ".content-digest/B/transcript.txt" --workers 0
```

### C. 图文笔记与小红书视频

```bash
# 图文（B站专栏 / 图文动态、小红书图文、雪球帖子）：默认模式抓正文 + 全部图片
python scripts/download.py --url "https://www.bilibili.com/read/cv12345678" --output ".content-digest/cv12345678"
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output ".content-digest/xxxxxxxx"
python scripts/download.py --url "https://xueqiu.com/1234567890/234567890" --output ".content-digest/xq234567890"

# 小红书视频笔记：先抓正文 + 封面，再下音频（转写）或视频（抽帧）
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output "$WORK"
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output "$WORK" --audio
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output "$WORK/video" --video
# → <id>.info.json + images/01.jpg…（图文 / 封面）；$WORK/<id>.m4a；$WORK/video/<id>.mp4
```

### D. 笔记保存路径

```bash
# 算笔记保存路径（<作者>/<yyyymmdd>-<标题>.md，并检查同名冲突）
# --info-json 用 A1 输出里的 info_json 路径（B站视频为 <id>_p1.info.json；B站图文 / 小红书 / 雪球为 <id>.info.json）
python scripts/note_path.py --info-json ".content-digest/BVxxxx/BVxxxx_p1.info.json" --base-dir .
```

### E. 本地笔记聚合（N:1）与增量更新

```bash
# 新建聚合：抽取一份或一批笔记（文件或目录均可）→ sources.md / sources.json，再按 note_template 写成一篇由 AI 自行起名的新笔记（./XX.md）
python scripts/ingest_notes.py --inputs "notes/a.md" "notes/b.pdf" "notes/c.docx" --output-dir ".content-digest/notes-legacy"

# 增量更新：把新笔记并入一篇成熟知识笔记（sources.md 以 [现有笔记] 为底稿，新来源编号顺延）→ 按 note_template 写回成熟笔记
python scripts/ingest_notes.py --inputs "notes/new.md" --base "知识库/成熟笔记.md" --output-dir ".content-digest/notes-update"
```

## 目录结构

```
content-digest/                  # 仓库 content-digest-skill 根目录 = 技能目录（安装目录名须为 content-digest）
├── SKILL.md                     # 技能定义与工作流（name: content-digest）
├── README.md / README_EN.md     # 中文 / 英文说明
├── LICENSE                      # MIT
├── config.example.env           # 配置模板（首次运行 setup_check.py 会自动生成 config.env 并写入解释器路径；其余项可复制后手工填写）
├── requirements-whisper.txt     # 本地转写依赖清单（faster-whisper==1.2.1）
├── references/
│   ├── note_template.md         # 内容知识笔记写作规范：模板 / 分类 / 字数上限 / 验收要求
│   ├── work_note_template.md    # 内容作品灵感笔记模板：D00–D15 + 写法与验收
│   ├── platform_notes.md        # 平台差异（B站 / 小红书 / 雪球）与排障
│   ├── prompt_templates.md      # 知识笔记差异写法：方法归纳 / 问答模式 / 长素材处理
│   ├── work_framework.md        # 作品十六维拆解框架
│   └── work_guides.md           # 类型语境、媒介抽样 / 影视转译、证据与原创边界
├── scripts/
│   ├── setup_check.py           # 依赖与能力检查（首次运行自动探测解释器并写入 config.env）
│   ├── download.py              # 字幕 / 音频 / 视频（B站视频用 yt-dlp）+ 图文分发（B站图文 / 小红书 / 雪球）
│   ├── xhs_note.py              # 小红书笔记：图文正文 + 图片 / 视频元信息 + 音视频直连下载（纯标准库）
│   ├── bili_note.py             # B站图文抓取：专栏 / 图文动态正文、元信息、图片（纯标准库）
│   ├── xueqiu_note.py           # 雪球图文抓取：帖子正文、元信息、图片（纯标准库）
│   ├── expand_links.py          # B站 UP 主 / 合集 / 系列链接 → 视频链接列表（纯标准库）
│   ├── batch_prepare.py         # 批量并发准备：抓字幕 / 提取文本 / 下载音频 → transcribe_jobs
│   ├── login_check.py           # B站 cookies 导入 / 登录态校验 / 投稿列表接口实测
│   ├── ingest_notes.py          # 本地笔记聚合 / 增量更新：md / txt / html / docx / pdf → sources.md（N:1，--base 并入成熟笔记）
│   ├── extract_subtitles.py     # 字幕（SRT/VTT/JSON）→ 带时间戳文本 + 覆盖率
│   ├── transcribe.py            # 本地 Whisper 转写（批推理 + 共享模型多线程并发）
│   ├── run_local.py             # 跨平台本地转写启动器
│   ├── extract_frames.py        # ffmpeg 抽帧 + frames.json
│   ├── note_path.py             # 计算笔记保存路径（含同名冲突检查）
│   └── utils.py                 # 共用函数
└── tests/
    └── smoke_test.py            # 冒烟测试（仅标准库，离线可跑）
```

## 可移植性说明

本仓库保持可移植的方式：

- **命名统一**：`SKILL.md` 的 `name: content-digest`、`CONTENT_DIGEST_*` 环境变量、默认目录 `.content-digest/` 与安装目录同名（仓库名 `content-digest-skill`）
- **只使用相对路径**：脚本与文档按技能目录相对引用（`scripts/...`、`references/...`），无 agent 特定占位符
- **本地转写启动**：`run_local.py` 依次探测 `CONTENT_DIGEST_PYTHON`（真实环境变量或 `config.env`）→ 当前解释器 → `PATH` 上的 `python3` / `python` → 常见 venv 目录（`~/venvs/*` 等）；首次运行 `setup_check.py` 会把探测到的解释器路径自动写入 `config.env`
- **依赖最小**：B站图文、小红书、雪球抓取与 B站链接展开只用标准库（`urllib` 解析 `__INITIAL_STATE__` / `SNOWMAN_STATUS`、调接口、下图片）；抽帧 MAE 为纯 Python，不用 numpy
- **环境自决**：`ffmpeg` 位置、模型镜像与代理只由标准环境变量决定（`CONTENT_DIGEST_FFMPEG_DIR` / `HF_ENDPOINT` / `HF_HOME` / `HTTPS_PROXY`）

## 许可

- [MIT](LICENSE)。
