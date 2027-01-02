# content-digest: Turn Content into Knowledge Notes and Work-Inspiration Notes

English | [简体中文](README.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/format-Agent%20Skills-blue.svg)](https://agentskills.io/specification)

Two tracks: turn Bilibili videos / posts, Xiaohongshu posts / videos, and Xueqiu posts into **concise, easy-to-look-up, worth-revisiting** knowledge notes (saved as `<creator>/<yyyymmdd>-<short-title>.md`); and distil novels / films / series / animation / comics into **work-inspiration notes** with transferable writing craft (saved in a same-named folder: `<work>-<author/director>/<work>-<author/director>.md`, 16 sections D00–D15).

`content-digest` is maintained as a standalone, portable skill. It binds to no specific agent or private config: no path placeholders, virtualenvs, or built-in mirror URLs; the core pipeline needs only a standard Python toolchain (`yt-dlp`, `ffmpeg`, etc. installed as needed). Drop the `content-digest/` directory into your agent's skills directory and it works.

## Features

**Input**
- **Bilibili**: videos and columns / image-text posts (`read/cv…`, `opus/…`); uploader / collection / series / overview links are first expanded into a video list (sortable by publish time, sliceable by count), then fetched concurrently.
- **Xiaohongshu**: text-and-image posts fetch body text, author, publish date, tags, and all images in original order; video posts fetch text and cover, and can download video / audio directly (audio transcription, key frames).
- **Xueqiu**: image-text posts fetch title, body (HTML converted to plain text), author, publish date, and all images in original order.
- **Local notes (N:1 merge / incremental update)**: one or more markdown / txt / html / docx / pdf files (legacy .doc must be converted first) are extracted with `scripts/ingest_notes.py` and merged into a single knowledge note named by the AI (`./XX.md`), compressing only when appropriate; `--base` merges new notes incrementally into a mature knowledge note.
- **Content works (work-inspiration notes)**: novels / films / series / animation / comics; given a title, source material (text / subtitles / chapters, etc.) or public sources, break them down along D00–D15 and extract transferable craft (no scraping scripts needed).
- Other platforms are not supported.

**Processing (video)**
- **Subtitles & transcription**: official subtitles → platform auto-subtitles → local Whisper transcription; transcription is local-only via `faster-whisper` (recommended) or `openai-whisper`, with no online API; multiple videos can share one loaded model for batch transcription.
- **Key frames**: uniform anchors + scene-change dual-track sampling, with timestamps and max gap, for visual analysis of charts, code, and step-by-step demos.

**Output**
- **Knowledge notes**: written as Markdown notes per the unified writing spec (next section); where relationships are clear, optional Mermaid diagrams may be added per the spec, at most one per section.
- **Work-inspiration notes**: by default a single D00–D15 inspiration note in a folder named after the file (`<work>-<author/director>/<work>-<author/director>.md`), with no extra structured attachments.

### Writing spec at a glance

The full writing spec for **knowledge notes** (ordinary / K-type templates, classification, length caps, Mermaid diagrams, acceptance): [`references/note_template.md`](references/note_template.md) (the single source of truth); below are only the ordinary template, the four length caps, naming, and K-type key points. **Work-inspiration notes** use a separate template and acceptance; see "Work-inspiration notes (D00–D15)" below.

```markdown
# <Original title (hashtags stripped, not rewritten)>

> <Summary: a judgment, ≤60 characters, with object or condition>

## 01 <Topic>
<One point per paragraph: topic sections as needed; no chronological recap, no restating the summary>

---

**Source**: <platform> · <creator> · <YYYY-MM-DD publish date> · <URL>
**Basis**: <as needed: materials actually used, e.g. official subtitles / auto subtitles / Whisper transcript / N key frames / N images; omit if none>
**Limits**: <only when true: subtitle gaps, missing images, unverified key visuals, uncertain transcription; delete the line otherwise>
```

| Size | Default total word cap |
|---|---|
| Video ≤5 min / 1–3 images | 550 characters |
| Video >5 and ≤20 min / 4–9 images | 900 characters |
| Video >20 and ≤60 min / 10–18 images | 1250 characters |
| Video >60 min / >18 images | 1600 characters |

- The cap counts the summary, optional key points, body and action; source and limits are not counted.
- Tiers are decided by size alone; exactly 5 / 20 / 60 min fall into the tier on the “≤” side (the one with the smaller word cap).

**File name**: `yyyymmdd` is the content's publish date (`upload_date` / Xiaohongshu publish time); if missing, fall back to the digest date and mark “（整理日）” (digest date) after the date in the Source line. The short title only drops hashtags and punctuation — the full title is kept and never truncated; multiple notes from the same creator on the same day are told apart by their titles.

**Knowledge-dense (K-type)**: use only when the body is independently retrievable questions or knowledge points (no ordering dependency between items); decide by content structure only, never by titles like “course” or speaking rate.
- Go straight into the Knowledge List by default; add an “Overview” only when a cross-item pattern truly exists.
- No whole-note word cap; per-entry target ≤200 characters.
- Coverage audit: “M identifiable units in source, C covered; missing items and reasons: …”; M counts original source units and cannot be replaced by the number of output rows.

**Mermaid diagrams (optional)**: draw only when a clear relationship is genuinely easier to grasp, at most one per section; when no clear relationship exists, draw nothing and leave no placeholder.

**Note aggregation (N:1) and incremental update**: one or more local notes (md / txt / html / docx / pdf) are extracted with `scripts/ingest_notes.py` and merged into a single knowledge note named by the AI (`./XX.md`); whether to compress depends on user request, source overlap and length (keep-first drops nothing essential; compressed mode only drops filler, repetition and minor examples); `--base <mature note>` merges new notes incrementally into a mature knowledge note (original structure kept, source numbers continue). Rules are in `references/note_template.md`「笔记聚合（N:1）与增量更新」.

**Work-inspiration notes (D00–D15)**: novels / films / series / animation / comics follow [`references/work_note_template.md`](references/work_note_template.md): by default a single `# 《Work Title》-Author/Director` plus sixteen sections (D00 meta, D01 promise, D02 world, D03 theme, D04 character arc, D05 relations & antagonists, D06 plot structure, D07 opening, D08 serial engine, D09 pacing & payoffs, D10 conflict & suspense, D11 emotion & expectation, D12 narration & style, D13 chapter craft, D14 reception data, D15 trope transfer) + source & boundaries; no plot recap, no chapter numbers / timecodes in the body, and knowledge-note length caps do not apply. Output goes into a folder named after the file: `<work>-<author/director>/<work>-<author/director>.md` (drafts, chapter cards and `reading/` live in the same folder; a user-specified directory gets the same-named subfolder). Only this single note is delivered; no separate structured report, cards, scoring, JSON pack, or migration sheet.

## Installation

This repository follows the [Agent Skills specification](https://agentskills.io/specification): the repo root is the skill directory, and `name: content-digest` in `SKILL.md` must match the install directory name. The GitHub repo is `content-digest-skill`; name the install directory `content-digest`:

```bash
# Option 1: git clone (recommended; easy to update with git pull --ff-only)
git clone https://github.com/HIROBOT2002/content-digest-skill.git ~/.workbuddy/skills/content-digest

# Cloning without a target directory yields content-digest-skill/; rename and move it into your skills directory:
#   mv content-digest-skill ~/.workbuddy/skills/content-digest

# Skills directories of other agents (adjust paths to their conventions):
#   Claude Code user-level: ~/.claude/skills/content-digest
#   project-level:          <project>/.claude/skills/content-digest or <project>/.agents/skills/content-digest

# Option 2: download the ZIP and extract it into your skills directory; final path must be <skills-dir>/content-digest/SKILL.md
```

Verify the install:

```bash
python ~/.workbuddy/skills/content-digest/scripts/setup_check.py
python ~/.workbuddy/skills/content-digest/tests/smoke_test.py
```

> Reload the agent session (or restart) for a newly added skill to appear. To upgrade: `git -C ~/.workbuddy/skills/content-digest pull --ff-only`.

## Dependencies

- Required: Python 3.9+
- As needed: `yt-dlp` (Bilibili videos only; not needed for image-text posts or Xiaohongshu video), `ffmpeg` / `ffprobe` (recommended, for audio extraction, key frames, Xiaohongshu video audio extraction, subtitle-to-srt conversion)
- Optional: `faster-whisper==1.2.1` (local transcription, recommended; see [`requirements-whisper.txt`](requirements-whisper.txt)) or `openai-whisper` (requires system ffmpeg)
- Optional: `playwright` (only for `login_check.py --login` automatic browser-login cookie export; `pip install playwright`, drives the system Edge / Chrome, no `playwright install` needed)
- As needed (PDF only, note aggregation): `pdftotext` (poppler) or any Python package among `pypdf` / `PyMuPDF` / `pdfplumber` / `pdfminer`; scanned PDFs without a text layer need OCR / vision

```bash
pip install -U yt-dlp
# Local transcription (faster-whisper): install requirements-whisper.txt in a dedicated venv as described below
# Install ffmpeg / ffprobe via your system package manager, or download a static build and add it to PATH
# (or point CONTENT_DIGEST_FFMPEG_DIR to the directory containing them)
```

> If `faster-whisper` fails with `open() got an unexpected keyword argument 'metadata_errors'`, a too-new PyAV is the cause; downgrade it: `pip install "av==15.1.0"`.

After installing, run `python scripts/setup_check.py` (on first run it detects the Python interpreter and writes `config.env` automatically).

### Local Whisper installation and configuration (agent-agnostic)

1. Install the pinned version into a dedicated venv (independent of WorkBuddy or any agent's bundled Python):
   - Linux / macOS: `python3 -m venv ~/venvs/whisper && ~/venvs/whisper/bin/python -m pip install -r requirements-whisper.txt`
   - Windows: `python -m venv %USERPROFILE%\venvs\whisper`, then run `%USERPROFILE%\venvs\whisper\Scripts\python.exe -m pip install -r requirements-whisper.txt` (PowerShell: use `$env:USERPROFILE`)
2. Run `python scripts/setup_check.py`: on first run it automatically detects the interpreter that has `faster-whisper` (`CONTENT_DIGEST_PYTHON` → current interpreter → `python3` / `python` on `PATH` → active venv / conda → common venv directories `~/venvs/*`, `~/.venvs/*`, `~/.virtualenvs/*`, plus `<drive>:/venvs/*` on Windows, e.g. `D:/venvs/whisper`) and writes its absolute path to `CONTENT_DIGEST_PYTHON` in `config.env` in the skill directory (the file is created if missing; an existing valid setting is never overwritten, a stale path is updated; `--init` forces re-detection and rewrite, `--no-init` only checks). You can still copy `config.example.env` to `config.env` and edit it by hand; real environment variables take precedence over `config.env`; `CONTENT_DIGEST_CONFIG` may point at another config file.
3. Confirm `config_init` (`written` / `action` / `file` / `value`) in the output, plus `local_whisper_python`, `local_whisper_version` (`1.2.1`), and `audio_transcribe_local: true`; `scripts/run_local.py` then uses that interpreter, and models are downloaded or read from the `HF_HOME` cache on first use.

> `requirements-whisper.txt` pins `faster-whisper==1.2.1`; optional VAD requires `onnxruntime` (without it, VAD is disabled and retried automatically).

## Environment variables and target environment

This project ships no private configuration; see `config.example.env` for the config template (copy it to `config.env` in the skill directory to take effect; environment variables take precedence over `config.env`). Cookies are passed via CLI flags, and tool mapping / write access are target-environment conventions:

### Environment variables

| Setting | Need | Notes |
|---|---|---|
| `CONTENT_DIGEST_PYTHON` | Optional | Absolute path to the interpreter with `faster-whisper`; set it in `config.env` in the skill directory (or a file named by `CONTENT_DIGEST_CONFIG`) or as a real environment variable (env wins); when unset, the first `setup_check.py` run detects it and writes `<skill dir>/config.env` (`--init` force refreshes, `--no-init` checks only); read by `run_local.py` and `setup_check.py` |
| `CONTENT_DIGEST_FFMPEG_DIR` | Optional | Directory containing `ffmpeg` / `ffprobe` when they are not on `PATH` |
| `HTTPS_PROXY` / `HTTP_PROXY` | Optional | Provided by the runtime when Bilibili / Xiaohongshu / Xueqiu access is restricted; read by `yt-dlp` and the scripts |
| `HF_ENDPOINT` / `HF_HOME` | Optional | Model mirror and cache directory, set by the user (no mirror built in); cached models load offline |
| `WHISPER_DISABLE_VAD=1` | Optional | Force VAD off (on by default; automatically disabled and retried when VAD filters out all speech or onnxruntime is unavailable) |

### Other runtime conventions

| Convention | Need | Notes |
|---|---|---|
| Cookies (Bilibili / Xiaohongshu / Xueqiu) | Only for login-gated / restricted content | Bilibili: `--cookies-from-browser <browser>` or `--cookies <path>` (`expand_links.py` and Bilibili posts also accept `--cookie "SESSDATA=..."`; `login_check.py` supports `--login` QR export or importing extension-exported cookies.txt / JSON, verifies login, and probes the uploader-list API); Xiaohongshu: `--cookie "a1=...; web_session=..."` or `--cookies <cookies.txt>`; Xueqiu: `--cookie "xq_a_token=..."` or `--cookies <cookies.txt>` (usually not needed for public posts). Sensitive credentials — never commit them (`.gitignore` ignores `assets/cookies/`) |
| Tool mapping | Target-agent adaptation | Viewing key frames / reading images / presenting files use the agent's file-reading, multimodal, and output capabilities; state clearly when images cannot be read |
| Workspace write access | Allowed by target environment | Temp files go to `.content-digest/<content-id>/`; notes go to `./<creator>/<yyyymmdd>-<short-title>.md`, local-note N:1 results go to `./XX.md` (`XX` named by the AI), and work-inspiration notes go to `./<work>-<author/director>/<work>-<author/director>.md` (folder and file share the same name; all relative to the current working directory) |

Docs use `python` (substitute `python3` if needed); frontmatter keeps only `name` / `description`; agents may add extra fields.

## Usage

In any skill-capable agent, give a link and a request; the agent follows `SKILL.md`:

```
Summarize the method in this Bilibili tutorial https://www.bilibili.com/video/BVxxxxx
Turn every video in this collection into notes https://space.bilibili.com/xxxx/lists/xxxx?type=season
Turn this Bilibili column into a note https://www.bilibili.com/read/cvxxxx
Turn this Xiaohongshu video into a note https://www.xiaohongshu.com/explore/xxxxxxxx
Turn this Xueqiu post into a note https://xueqiu.com/xxxx/xxxx
Turn this novel into an inspiration note I can revisit later: "死人经"
Break down only the opening information gap in this series, and state what material you saw
What is this video about? [URL]
```

## Manual usage (debugging)

### A. Single video (download → extract subtitles → transcribe → key frames)

```bash
# A1 Video: fetch subtitles + metadata only
python scripts/download.py --url "URL" --output ".content-digest/BVxxxx"

# A2 Extract text (with timestamps and coverage report)
python scripts/extract_subtitles.py --input-dir ".content-digest/BVxxxx" \
  --output ".content-digest/BVxxxx/transcript.txt" --timestamps

# A3 When subtitles fall short, transcribe locally (auto-picks a faster-whisper interpreter; batched inference --batch-size 8; --beam-size 1 is faster)
python scripts/download.py --url "URL" --output ".content-digest/BVxxxx" --audio
python scripts/run_local.py --input-dir ".content-digest/BVxxxx" \
  --output ".content-digest/BVxxxx/transcript.txt" --model turbo --timestamps --language zh

# A4 When visuals matter, extract key frames (default dual: anchor floor + scene-change points)
python scripts/download.py --url "URL" --output ".content-digest/BVxxxx/video" --video
python scripts/extract_frames.py --input "<video file>" \
  --output-dir ".content-digest/BVxxxx/frames" --max-frames 24
```

### B. Batch from collection links (expand → concurrent prep → batch transcription)

```bash
# B1 Expand a Bilibili uploader / collection / series / overview link into a video list (--order asc|desc, --limit N; add --cookies-from-browser chrome if the upload list is rate-limited)
python scripts/expand_links.py --url "https://space.bilibili.com/<mid>/lists/<id>?type=season"

# B2 Batch prep: expand → subtitles / text / audio → transcribe_jobs (--workers default 3, max 8)
python scripts/batch_prepare.py --url "https://space.bilibili.com/<mid>/lists/<id>?type=season" --limit 5
#     or feed the expand_links.py output: python scripts/batch_prepare.py --links .content-digest/links.json

# B2b (optional) If the upload list is risk-controlled: import Bilibili cookies → verify login → probe the uploader-list API (defaults to assets/cookies/bilibili.txt; --login for QR export)
python scripts/login_check.py --cookies "cookies.txt" --test-space 517327498

# B3 Batch-transcribe videos: repeat --input-dir/--output in pairs; jobs share one model (--workers 0 = auto, up to 3 threads on GPU); pairs come from transcribe_jobs[]
python scripts/run_local.py --input-dir ".content-digest/A" --output ".content-digest/A/transcript.txt" \
  --input-dir ".content-digest/B" --output ".content-digest/B/transcript.txt" --workers 0
```

### C. Posts and Xiaohongshu videos

```bash
# Posts (Bilibili column / image-text post, Xiaohongshu post, Xueqiu post): default mode fetches text + all images
python scripts/download.py --url "https://www.bilibili.com/read/cv12345678" --output ".content-digest/cv12345678"
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output ".content-digest/xxxxxxxx"
python scripts/download.py --url "https://xueqiu.com/1234567890/234567890" --output ".content-digest/xq234567890"

# Xiaohongshu video post: fetch text + cover first, then audio (transcription) or video (key frames)
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output "$WORK"
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output "$WORK" --audio
python scripts/download.py --url "https://www.xiaohongshu.com/explore/xxxxxxxx" --output "$WORK/video" --video
# → <id>.info.json + images/01.jpg… (post / cover); $WORK/<id>.m4a; $WORK/video/<id>.mp4
```

### D. Note save path

```bash
# Compute the note save path (<creator>/<yyyymmdd>-<title>.md) and check for name collisions
# Pass the info_json path from A1 (Bilibili video: <id>_p1.info.json; Bilibili post / Xiaohongshu / Xueqiu: <id>.info.json)
python scripts/note_path.py --info-json ".content-digest/BVxxxx/BVxxxx_p1.info.json" --base-dir .
```

### E. Local note aggregation (N:1) and incremental update

```bash
# New aggregation: extract one or more notes (files or directories) → sources.md / sources.json, then write one AI-named note (./XX.md) per note_template
python scripts/ingest_notes.py --inputs "notes/a.md" "notes/b.pdf" "notes/c.docx" --output-dir ".content-digest/notes-legacy"

# Incremental update: merge new notes into a mature knowledge note (sources.md starts with [现有笔记]; new source numbers continue) → write back per note_template
python scripts/ingest_notes.py --inputs "notes/new.md" --base "knowledge-base/mature-note.md" --output-dir ".content-digest/notes-update"
```

## Repository layout

```
content-digest/                  # repo content-digest-skill root = skill directory (install dir must be content-digest)
├── SKILL.md                     # skill definition and workflow (name: content-digest)
├── README.md / README_EN.md     # Chinese / English docs
├── LICENSE                      # MIT
├── config.example.env           # config template (first setup_check.py run creates config.env with the interpreter path; copy to edit the rest)
├── requirements-whisper.txt     # local transcription dependencies (faster-whisper==1.2.1)
├── references/
│   ├── note_template.md         # knowledge-note writing spec: templates / classification / length caps / acceptance
│   ├── work_note_template.md    # work-inspiration note template: D00–D15 + writing rules and acceptance
│   ├── platform_notes.md        # platform differences (Bilibili / Xiaohongshu / Xueqiu) and troubleshooting
│   ├── prompt_templates.md      # knowledge-note guides: method summary / Q&A mode / long-material handling
│   ├── work_framework.md        # 16-dimension framework for works
│   └── work_guides.md           # genre context, source sampling / film transfer, evidence & originality boundaries
├── scripts/
│   ├── setup_check.py           # dependency and capability check (first run detects the interpreter and writes config.env)
│   ├── download.py              # subtitles / audio / video (yt-dlp for Bilibili videos) + post dispatch (Bilibili / Xiaohongshu / Xueqiu)
│   ├── xhs_note.py              # Xiaohongshu notes: post text + images / video metadata + direct media download (stdlib only)
│   ├── bili_note.py             # Bilibili posts: column / image-text post text, metadata, images (stdlib only)
│   ├── xueqiu_note.py           # Xueqiu posts: status text, metadata, images (stdlib only)
│   ├── expand_links.py          # Bilibili uploader / collection / series link → video list (stdlib only)
│   ├── batch_prepare.py         # concurrent batch prep: subtitles / text / audio → transcribe_jobs
│   ├── login_check.py           # Bilibili cookies import / login check / uploader-list API probe
│   ├── ingest_notes.py          # local note aggregation / incremental update: md / txt / html / docx / pdf → sources.md (N:1, --base merges into a mature note)
│   ├── extract_subtitles.py     # subtitles (SRT/VTT/JSON) → timestamped text + coverage
│   ├── transcribe.py            # local Whisper transcription (batched inference + shared-model job threads)
│   ├── run_local.py             # cross-platform local transcription launcher
│   ├── extract_frames.py        # ffmpeg key frames + frames.json
│   ├── note_path.py             # compute note save path (with collision check)
│   └── utils.py                 # shared helpers
└── tests/
    └── smoke_test.py            # smoke tests (stdlib only, runs offline)
```

## Portability

How this repository stays portable:

- **Unified naming**: `name: content-digest`, `CONTENT_DIGEST_*`, default dir `.content-digest/`, and the install dir name all match (repo: `content-digest-skill`)
- **Relative paths only**: scripts and docs reference `scripts/...` / `references/...` relative to the skill directory, with no agent-specific placeholders
- **Local transcription launcher**: `run_local.py` probes `CONTENT_DIGEST_PYTHON` (real env var or `config.env`) → current interpreter → `python3` / `python` on `PATH` → common venv directories (`~/venvs/*` etc.); the first `setup_check.py` run writes the detected interpreter path to `config.env` automatically
- **Minimal dependencies**: Bilibili post, Xiaohongshu, and Xueqiu scraping plus Bilibili link expansion use only the standard library (`urllib` parses `__INITIAL_STATE__` / `SNOWMAN_STATUS`, calls APIs, downloads images); frame-diff MAE is pure Python, no numpy
- **Environment decides**: `ffmpeg` location, model mirrors, and proxies come only from standard env vars (`CONTENT_DIGEST_FFMPEG_DIR` / `HF_ENDPOINT` / `HF_HOME` / `HTTPS_PROXY`)

## License

- License: [MIT](LICENSE).
