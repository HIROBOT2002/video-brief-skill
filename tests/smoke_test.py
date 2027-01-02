#!/usr/bin/env python3
"""content-digest 冒烟测试：校验仓库结构、脚本可用性与离线端到端调用。

仅使用标准库，不依赖网络；需要 ffmpeg/ffprobe 的抽帧用例在缺失时自动跳过。

用法：
    python tests/smoke_test.py
"""

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
CHILD_ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")

_results = []


def check(name, ok, detail=""):
    ok = bool(ok)
    _results.append((name, ok))
    line = ("[PASS] " if ok else "[FAIL] ") + name
    if detail:
        line += " -- " + str(detail)
    print(line)
    return ok


def skip(name, reason):
    _results.append((name, True))
    print("[SKIP] " + name + " -- " + reason)


def run(args, timeout=180):
    return subprocess.run(
        [str(a) for a in args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, env=CHILD_ENV,
    )


def parse_json_stdout(stdout):
    """脚本约定 stdout 输出 JSON；setup_check 在 JSON 之前还有人类可读日志。"""
    text = (stdout or "").strip()
    start = text.find("{")
    while start != -1:
        try:
            return json.loads(text[start:])
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
    raise ValueError("stdout 中没有可解析的 JSON: " + text[:200])


def frontmatter_value(fm, key):
    match = re.search(r"^" + re.escape(key) + r":[ \t]*(.*?)[ \t]*$", fm, re.MULTILINE)
    return match.group(1).strip() if match else ""


def repo_name_from_git():
    """origin 远程的仓库名：直接 git clone 后检出目录可以叫仓库名，安装目录则必须是技能名。"""
    try:
        proc = subprocess.run(
            ["git", "-C", str(ROOT), "remote", "get-url", "origin"],
            capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    url = (proc.stdout or "").strip().rstrip("/")
    if url.endswith(".git"):
        url = url[:-4]
    return url.split("/")[-1] if url else ""


def test_structure():
    skill_md = ROOT / "SKILL.md"
    if not check("SKILL.md 存在", skill_md.is_file()):
        return
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    fm = match.group(1) if match else ""
    name = frontmatter_value(fm, "name")
    description = frontmatter_value(fm, "description")

    check("frontmatter 可解析且包含 name/description", bool(match and name and description))
    repo_name = repo_name_from_git()
    dir_ok = ROOT.name == name or (bool(repo_name) and ROOT.name == repo_name)
    check(
        "name 符合规范且与目录名一致（仓库检出目录允许为仓库名）",
        bool(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name))
        and len(name) <= 64
        and dir_ok,
        "name={0} dir={1} repo={2}".format(name, ROOT.name, repo_name or "-"),
    )
    check(
        "description 长度在 1..1024 字符内",
        1 <= len(description) <= 1024,
        str(len(description)) + " chars",
    )
    line_count = len(text.splitlines())
    check("SKILL.md 不超过 500 行", line_count <= 500, str(line_count) + " lines")

    refs = sorted(set(re.findall(r"(?:scripts|references|assets)/[A-Za-z0-9_.\-/]+", text)))
    missing = [r for r in refs if not (ROOT / r.rstrip("/")).exists()]
    check(
        "SKILL.md 引用的相对路径均存在",
        not missing,
        "missing={0}".format(missing) if missing else str(len(refs)) + " refs",
    )


def test_scripts_compile():
    scripts = sorted(SCRIPTS.glob("*.py"))
    failed = []
    for script in scripts:
        try:
            compile(script.read_text(encoding="utf-8"), str(script), "exec")
        except SyntaxError as exc:
            failed.append("{0}: {1}".format(script.name, exc))
    check(
        "scripts/ 下全部脚本语法正确",
        bool(scripts) and not failed,
        "; ".join(failed) or str(len(scripts)) + " files",
    )


def test_utils():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import utils
    finally:
        sys.path.pop(0)

    cases = {
        "https://www.bilibili.com/video/BV1xx411c7BF": "BV1xx411c7BF",
        "https://b23.tv/BV1xx411c7BF": "BV1xx411c7BF",
        "https://b23.tv/abcdef": "b23-abcdef",
        "https://www.xiaohongshu.com/explore/6411cf99000000001300b6d9": "6411cf99000000001300b6d9",
        "https://www.xiaohongshu.com/discovery/item/674051740000000007027a15?xsec_token=abc": "674051740000000007027a15",
        "http://xhslink.com/a/AbCd1234": "xhs-AbCd1234",
        "https://www.bilibili.com/read/cv54575345?spm_id_from=333.1": "cv54575345",
        "https://www.bilibili.com/read/mobile?id=54575345": "cv54575345",
        "https://www.bilibili.com/opus/1288262718747312150": "opus1288262718747312150",
        "https://m.bilibili.com/opus/123456": "opus123456",
        "https://t.bilibili.com/1288305969116217393": "opus1288305969116217393",
        "https://xueqiu.com/7442138062/423107570?from=timeline": "xq423107570",
        "https://www.xueqiu.com/7442138062/423107570": "xq423107570",
        "https://example.com/whatever": "video",
    }
    bad = {url: utils.extract_video_id(url) for url, want in cases.items()
           if utils.extract_video_id(url) != want}
    check("utils.extract_video_id 用例通过", not bad, str(bad) if bad else str(len(cases)) + " cases")
    check(
        "utils.detect_video_platform 用例通过（B站 / 小红书；未支持链接为 unknown）",
        utils.detect_video_platform("https://www.bilibili.com/video/BV1") == "bilibili"
        and utils.detect_video_platform("https://www.xiaohongshu.com/explore/6411cf99000000001300b6d9") == "xiaohongshu"
        and utils.detect_video_platform("http://xhslink.com/a/AbCd1234") == "xiaohongshu"
        and utils.detect_video_platform("https://www.youtube.com/watch?v=x") == "unknown"
        and utils.detect_video_platform("https://example.com/v/1") == "unknown"
        and utils.detect_video_platform("https://xueqiu.com/7442138062/423107570") == "xueqiu",
    )
    note_parse_ok = (
        utils.parse_bilibili_note("https://www.bilibili.com/read/cv54575345?spm_id_from=333.1")
        == {"kind": "article", "id": "cv54575345", "url": "https://www.bilibili.com/read/cv54575345"}
        and utils.parse_bilibili_note("https://www.bilibili.com/read/mobile?id=54575345")
        == {"kind": "article", "id": "cv54575345", "url": "https://www.bilibili.com/read/cv54575345"}
        and utils.parse_bilibili_note("https://www.bilibili.com/opus/1288262718747312150")
        == {"kind": "opus", "id": "1288262718747312150", "url": "https://www.bilibili.com/opus/1288262718747312150"}
        and utils.parse_bilibili_note("https://m.bilibili.com/opus/123456")
        == {"kind": "opus", "id": "123456", "url": "https://www.bilibili.com/opus/123456"}
        and utils.parse_bilibili_note("https://t.bilibili.com/1288305969116217393")
        == {"kind": "opus", "id": "1288305969116217393", "url": "https://www.bilibili.com/opus/1288305969116217393"}
        and utils.parse_bilibili_note("https://www.bilibili.com/video/BV1xx411c7BF") is None
        and utils.parse_bilibili_note("https://space.bilibili.com/517327498/lists") is None
        and utils.parse_xueqiu_note("https://xueqiu.com/7442138062/423107570?from=timeline")
        == {"uid": "7442138062", "id": "423107570", "url": "https://xueqiu.com/7442138062/423107570"}
        and utils.parse_xueqiu_note("https://www.xueqiu.com/7442138062/423107570")
        == {"uid": "7442138062", "id": "423107570", "url": "https://xueqiu.com/7442138062/423107570"}
        and utils.parse_xueqiu_note("https://xueqiu.com/S/SH600519") is None
        and utils.parse_xueqiu_note("https://xueqiu.com/7442138062") is None
        and utils.parse_xueqiu_note("https://example.com/7442138062/423107570") is None
    )
    check("utils 图文链接识别：B站专栏 / opus / t.bilibili、雪球帖子与平台检测", note_parse_ok)


def _write(path, content):
    path.write_text(content, encoding="utf-8")


def test_extract_subtitles():
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        _write(tmp / "demo.info.json", json.dumps({"title": "demo", "duration": 120}))
        long_line1 = "这是一段用于验证字幕解析的中文内容，时间戳应被保留。" * 6
        long_line2 = "第二段字幕用于补足文本长度并检查覆盖率是否正确计算。" * 6
        srt_ok = (
            "1\n00:00:00,000 --> 00:00:04,000\n" + long_line1 + "\n\n"
            "2\n00:01:30,000 --> 00:01:58,000\n" + long_line2 + "\n"
        )
        _write(tmp / "demo.zh-Hans.srt", srt_ok)
        out = tmp / "transcript.txt"
        proc = run([sys.executable, SCRIPTS / "extract_subtitles.py",
                    "--input-dir", tmp, "--output", out, "--timestamps"])
        payload = parse_json_stdout(proc.stdout)
        body = out.read_text(encoding="utf-8") if out.exists() else ""
        check(
            "extract_subtitles 端到端：时间戳 + 覆盖率 + verdict=ok",
            proc.returncode == 0 and payload.get("success") is True
            and payload.get("verdict") == "ok"
            and isinstance(payload.get("coverage"), float) and 0.9 <= payload["coverage"] <= 1.0
            and "[00:00:00]" in body and "[00:01:30]" in body,
            "coverage={0} verdict={1}".format(payload.get("coverage"), payload.get("verdict")),
        )

    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        _write(tmp / "short.info.json", json.dumps({"title": "short", "duration": 60}))
        _write(tmp / "short.en.srt", "1\n00:00:00,000 --> 00:00:02,000\nshort\n")
        proc = run([sys.executable, SCRIPTS / "extract_subtitles.py",
                    "--input-dir", tmp, "--output", tmp / "t.txt"])
        payload = parse_json_stdout(proc.stdout)
        check(
            "extract_subtitles 覆盖不足判定",
            str(payload.get("verdict", "")).startswith("insufficient"),
            str(payload.get("verdict")),
        )


def test_setup_check():
    proc = run([sys.executable, SCRIPTS / "setup_check.py"])
    try:
        payload = parse_json_stdout(proc.stdout)
    except ValueError as exc:
        check("setup_check 输出可解析 JSON", False, str(exc))
        return
    ok = (
        proc.returncode in (0, 1)
        and isinstance(payload.get("capabilities"), dict)
        and set(payload["capabilities"]) >= {
            "subtitles", "xiaohongshu_note", "bilibili_links", "audio_transcribe_local",
            "srt_conversion", "frame_extraction", "notes_ingest", "notes_pdf",
            "bilibili_note", "xiaohongshu_video", "xueqiu_note", "work_notes",
        }
        and payload["capabilities"].get("notes_ingest") is True
        and payload["capabilities"].get("bilibili_note") is True
        and payload["capabilities"].get("xiaohongshu_video") is True
        and payload["capabilities"].get("xueqiu_note") is True
        and payload["capabilities"].get("work_notes") is True
        and "audio_transcribe_api" not in payload["capabilities"]
        and "openai_api_key" not in payload
        and isinstance(payload.get("missing_required"), list)
        and "config_file" in payload and isinstance(payload.get("config"), dict)
        and "local_whisper_version" in payload
        and isinstance(payload.get("config_init"), dict)
        and "written" in payload["config_init"]
        and isinstance(payload.get("warnings"), list)
    )
    check(
        "setup_check 输出可解析 JSON 且含能力矩阵（不含 API 转写）",
        ok,
        "ok={0} missing={1}".format(payload.get("ok"), payload.get("missing_required")),
    )


def test_cli_help():
    scripts = ["download.py", "transcribe.py", "extract_subtitles.py", "extract_frames.py",
               "xhs_note.py", "bili_note.py", "xueqiu_note.py", "expand_links.py",
               "batch_prepare.py", "login_check.py", "ingest_notes.py", "setup_check.py"]
    bad = []
    for name in scripts:
        proc = run([sys.executable, SCRIPTS / name, "--help"])
        if proc.returncode != 0 or "usage" not in (proc.stdout or "").lower():
            bad.append(name)
    check(
        "主要脚本 --help 可运行",
        not bad,
        "failed={0}".format(bad) if bad else str(len(scripts)) + " scripts",
    )


def test_local_transcribe_only():
    proc = run([sys.executable, SCRIPTS / "transcribe.py", "--help"])
    help_text = (proc.stdout or "") + (proc.stderr or "")
    banned = ["--api" + "-key", "--lo" + "cal"]
    check(
        "transcribe 仅本地模型（无 API 参数）",
        proc.returncode == 0 and not any(flag in help_text for flag in banned),
    )


def test_no_online_transcribe_api():
    banned = ["OPENAI_API_KEY", "Whisper API", "--api-key", "openai_api_key", "transcribe_api"]
    hits = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
            continue
        if path.suffix.lower() not in (".py", ".md", ".env", ".txt", ".example") \
                and path.name != ".gitignore":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for token in banned:
            if token in text:
                hits.append(path.relative_to(ROOT).as_posix() + ":" + token)
    check("仓库（除测试外）无在线转写 API 残留", not hits, str(hits) if hits else "clean")


def test_no_youtube_residue():
    banned = ["youtube", "youtu.be"]
    hits = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or "tests" in path.parts:
            continue
        if path.suffix.lower() not in (".py", ".md", ".env", ".txt", ".example") \
                and path.name != ".gitignore":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        for token in banned:
            if token in text:
                hits.append(path.relative_to(ROOT).as_posix() + ":" + token)
    check("仓库（除测试外）无 YouTube 残留", not hits, str(hits) if hits else "clean")


def _template_blocks(text):
    """取出文中全部 ```markdown 代码块。"""
    return [m.group(1).strip() for m in re.finditer(r"```markdown\s*\n(.*?)```", text, re.DOTALL)]


def test_whisper_config():
    """Whisper 安装方式与配置文件：config.env 解析、环境变量优先、文档与固定版本清单。"""
    sys.path.insert(0, str(SCRIPTS))
    try:
        import utils
    finally:
        sys.path.pop(0)

    req = ROOT / "requirements-whisper.txt"
    req_text = req.read_text(encoding="utf-8") if req.is_file() else ""
    example = (ROOT / "config.example.env").read_text(encoding="utf-8")
    skill_text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")

    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        cfg = tmp / "config.env"
        cfg.write_text(
            "# comment\n"
            'CONTENT_DIGEST_PYTHON="/opt/whisper/bin/python"\n'
            "export CONTENT_DIGEST_TEST_KEY = value with spaces\n"
            "EMPTY_KEY=\n",
            encoding="utf-8")
        parsed = utils.read_env_file(cfg)
        old_python = os.environ.get("CONTENT_DIGEST_PYTHON")
        old_test = os.environ.get("CONTENT_DIGEST_TEST_KEY")
        old_cfg_env = os.environ.get("CONTENT_DIGEST_CONFIG")
        old_loaded = getattr(utils, "_LOADED_CONFIG_FILE", None)
        try:
            os.environ.pop("CONTENT_DIGEST_PYTHON", None)
            os.environ.pop("CONTENT_DIGEST_TEST_KEY", None)
            os.environ.pop("CONTENT_DIGEST_CONFIG", None)
            path, loaded = utils.load_config_file(explicit=str(cfg))
            first = (
                parsed.get("CONTENT_DIGEST_PYTHON") == "/opt/whisper/bin/python"
                and parsed.get("CONTENT_DIGEST_TEST_KEY") == "value with spaces"
                and "EMPTY_KEY" not in loaded
                and path == str(cfg)
                and os.environ.get("CONTENT_DIGEST_PYTHON") == "/opt/whisper/bin/python"
                and os.environ.get("CONTENT_DIGEST_TEST_KEY") == "value with spaces"
                and "CONTENT_DIGEST_PYTHON" in loaded
                and utils.loaded_config_file() == str(cfg)
            )
            cfg2 = tmp / "config2.env"
            cfg2.write_text("CONTENT_DIGEST_PYTHON=/other/python\n", encoding="utf-8")
            os.environ["CONTENT_DIGEST_PYTHON"] = "/keep/python"
            _, loaded2 = utils.load_config_file(explicit=str(cfg2))
            second = (os.environ.get("CONTENT_DIGEST_PYTHON") == "/keep/python"
                      and "CONTENT_DIGEST_PYTHON" not in loaded2)
            os.environ["CONTENT_DIGEST_CONFIG"] = str(cfg2)
            os.environ.pop("CONTENT_DIGEST_PYTHON", None)
            resolved = utils.resolve_config_file()
            missing = utils.resolve_config_file(explicit=str(tmp / "nope.env"))
            third = resolved == str(cfg2) and missing is None
        finally:
            os.environ.pop("CONTENT_DIGEST_CONFIG", None)
            if old_cfg_env is not None:
                os.environ["CONTENT_DIGEST_CONFIG"] = old_cfg_env
            if old_python is None:
                os.environ.pop("CONTENT_DIGEST_PYTHON", None)
            else:
                os.environ["CONTENT_DIGEST_PYTHON"] = old_python
            if old_test is None:
                os.environ.pop("CONTENT_DIGEST_TEST_KEY", None)
            else:
                os.environ["CONTENT_DIGEST_TEST_KEY"] = old_test
            utils._LOADED_CONFIG_FILE = old_loaded
    check(
        "config.env：KEY=VALUE / 引号 / export / 注释解析；环境变量优先；CONTENT_DIGEST_CONFIG 可指定且缺文件报空",
        first and second and third,
        "first={0} second={1} third={2}".format(first, second, third),
    )

    readme_en = (ROOT / "README_EN.md").read_text(encoding="utf-8")
    platform_notes = (ROOT / "references" / "platform_notes.md").read_text(encoding="utf-8")
    docs_ok = (
        req.is_file() and "faster-whisper==1.2.1" in req_text
        and "setup_check.py" in req_text and "自动探测" in req_text
        and "config.env" in example and "CONTENT_DIGEST_PYTHON=" in example
        and "requirements-whisper.txt" in example and "setup_check.py" in example
        and "config.env" in skill_text and "requirements-whisper.txt" in skill_text
        and "local_whisper_version" in skill_text and "CONTENT_DIGEST_CONFIG" in skill_text
        and "config_init" in skill_text and "--init" in skill_text and "--no-init" in skill_text
        and "config.env" in readme and "requirements-whisper.txt" in readme
        and "config_init" in readme and "config_init" in readme_en
        and "--init" in readme and "--init" in readme_en
        and "config_init" in platform_notes
        and "config.env" in gitignore
    )
    check(
        "Whisper 安装与配置齐全：requirements-whisper.txt 固定 1.2.1；config.example.env / SKILL / README 说明 config.env 指定解释器与首次自动写入",
        docs_ok,
        "requirements={0}".format(bool(req_text)),
    )


def _whisper_stub_dir(tmp):
    """构造只含 faster_whisper 桩模块 + dist-info 的目录：放进 PYTHONPATH 即视为该解释器装了 faster-whisper。"""
    stub = tmp / "stub"
    stub.mkdir(parents=True, exist_ok=True)
    (stub / "faster_whisper.py").write_text("__version__ = '1.2.1'\n", encoding="utf-8")
    dist = stub / "faster_whisper-1.2.1.dist-info"
    dist.mkdir(exist_ok=True)
    (dist / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: faster-whisper\nVersion: 1.2.1\n", encoding="utf-8")
    return stub


def test_config_init():
    """首次安装自动探测解释器并写入 config.env；write_config_value 保留其它配置；--init / --no-init 行为。"""
    sys.path.insert(0, str(SCRIPTS))
    try:
        import utils
    finally:
        sys.path.pop(0)

    def norm(path):
        return os.path.normcase(os.path.abspath(str(path)))

    with tempfile.TemporaryDirectory(prefix="content-digest_init_") as tmp:
        tmp = Path(tmp)
        # 1) write_config_value：新建 / 更新 / 相同值 / 追加 / 含空格路径，保留注释与其它键
        cfg = tmp / "nested" / "config.env"
        p1, a1 = utils.write_config_value("CONTENT_DIGEST_PYTHON", "/opt/whisper/bin/python",
                                          explicit=str(cfg))
        created_ok = (a1 == "created" and Path(p1) == cfg and cfg.is_file()
                      and utils.read_env_file(cfg).get("CONTENT_DIGEST_PYTHON") == "/opt/whisper/bin/python")
        cfg.write_text("# 注释\nCONTENT_DIGEST_PYTHON=/old/python\nHTTPS_PROXY=http://127.0.0.1:7890\n",
                       encoding="utf-8")
        _, a2 = utils.write_config_value("CONTENT_DIGEST_PYTHON", "/new/python", explicit=str(cfg))
        text2 = cfg.read_text(encoding="utf-8")
        updated_ok = (a2 == "updated" and "# 注释" in text2
                      and "HTTPS_PROXY=http://127.0.0.1:7890" in text2
                      and utils.read_env_file(cfg).get("CONTENT_DIGEST_PYTHON") == "/new/python"
                      and "/old/python" not in text2)
        mtime_before = cfg.stat().st_mtime_ns
        _, a3 = utils.write_config_value("CONTENT_DIGEST_PYTHON", "/new/python", explicit=str(cfg))
        unchanged_ok = a3 == "unchanged" and cfg.stat().st_mtime_ns == mtime_before
        cfg3 = tmp / "append.env"
        cfg3.write_text("HTTP_PROXY=http://127.0.0.1:7890\n", encoding="utf-8")
        _, a4 = utils.write_config_value("CONTENT_DIGEST_PYTHON", "C:/Program Files/whisper/python.exe",
                                         explicit=str(cfg3))
        appended_ok = (a4 == "appended"
                       and "HTTP_PROXY=http://127.0.0.1:7890" in cfg3.read_text(encoding="utf-8")
                       and utils.read_env_file(cfg3).get("CONTENT_DIGEST_PYTHON")
                       == "C:/Program Files/whisper/python.exe")
        check(
            "write_config_value：新建 / 更新 / 相同值 / 追加 / 含空格路径，保留注释与其它配置",
            created_ok and updated_ok and unchanged_ok and appended_ok,
            "actions={0},{1},{2},{3}".format(a1, a2, a3, a4),
        )

        # 2) 候选解释器：含当前解释器与 ~/venvs/* 下的解释器
        fake_home = tmp / "home"
        venv_exe = fake_home / "venvs" / "whisper" / (
            "Scripts/python.exe" if os.name == "nt" else "bin/python")
        venv_exe.parent.mkdir(parents=True)
        venv_exe.write_text("", encoding="utf-8")
        candidates = utils.whisper_python_candidates(home=fake_home)
        cand_norm = [norm(c) for c in candidates]
        check(
            "whisper_python_candidates：含当前解释器与 ~/venvs/* 解释器",
            norm(sys.executable) in cand_norm and norm(venv_exe) in cand_norm,
            "candidates={0}".format(len(candidates)),
        )

        # 3) 端到端：首次运行 setup_check.py 自动探测并写入 config.env；二次运行不覆盖；--no-init 不写；失效路径自动更新
        stub = _whisper_stub_dir(tmp)
        expected = Path(sys.executable).resolve().as_posix()
        auto_cfg = tmp / "auto.env"
        env = dict(CHILD_ENV, PYTHONPATH=str(stub), CONTENT_DIGEST_CONFIG=str(auto_cfg))
        env.pop("CONTENT_DIGEST_PYTHON", None)
        cmd = [sys.executable, str(SCRIPTS / "setup_check.py")]

        def run_check(extra=None, run_env=None):
            proc = subprocess.run(cmd + list(extra or []), capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=120,
                                  env=run_env or env)
            return proc, parse_json_stdout(proc.stdout)

        _, first = run_check()
        stored = utils.read_env_file(auto_cfg).get("CONTENT_DIGEST_PYTHON") if auto_cfg.is_file() else ""
        first_ok = (
            auto_cfg.is_file() and stored == expected
            and first.get("config_init", {}).get("written") is True
            and first["config_init"].get("action") == "created"
            and first["config_init"].get("file") == str(auto_cfg)
            and first.get("config_file") == str(auto_cfg)
            and norm(first.get("local_whisper_python")) == norm(sys.executable)
            and first.get("local_whisper_version") == "1.2.1"
        )
        text_before = auto_cfg.read_text(encoding="utf-8")
        _, second = run_check()
        second_ok = (
            second.get("config_init", {}).get("written") is False
            and second.get("config_init", {}).get("action") is None
            and second.get("config_init", {}).get("file") is None
            and auto_cfg.read_text(encoding="utf-8") == text_before
        )
        noinit_cfg = tmp / "noinit.env"
        env_noinit = dict(env, CONTENT_DIGEST_CONFIG=str(noinit_cfg))
        _, third = run_check(["--no-init"], env_noinit)
        noinit_ok = (
            not noinit_cfg.exists()
            and third.get("config_init", {}).get("written") is False
            and third.get("config_init", {}).get("action") is None
        )
        stale_cfg = tmp / "stale.env"
        stale_cfg.write_text("CONTENT_DIGEST_PYTHON=/no/such/python\n", encoding="utf-8")
        env_stale = dict(env, CONTENT_DIGEST_CONFIG=str(stale_cfg))
        _, fourth = run_check(None, env_stale)
        stale_ok = (
            utils.read_env_file(stale_cfg).get("CONTENT_DIGEST_PYTHON") == expected
            and fourth.get("config_init", {}).get("action") == "updated"
            and fourth.get("config_init", {}).get("written") is True
        )
        check(
            "首次运行 setup_check 自动探测并写入 config.env；已有有效配置不覆盖；--no-init 不写；失效路径自动更新",
            first_ok and second_ok and noinit_ok and stale_ok,
            "first={0} second={1} noinit={2} stale={3}".format(first_ok, second_ok, noinit_ok, stale_ok),
        )


def test_note_template():
    skill_text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_en = (ROOT / "README_EN.md").read_text(encoding="utf-8")
    tpl_path = ROOT / "references" / "note_template.md"
    tpl_text = tpl_path.read_text(encoding="utf-8") if tpl_path.is_file() else ""
    prompt_path = ROOT / "references" / "prompt_templates.md"
    prompt_text = prompt_path.read_text(encoding="utf-8") if prompt_path.is_file() else ""

    blocks = _template_blocks(tpl_text)
    ordinary = blocks[0] if blocks else ""
    k_block = blocks[1] if len(blocks) > 1 else ""

    # 1) 单一写作规范：模板/分类/字数/验收只在 note_template.md；SKILL.md 只引用不重复；prompt_templates 只留差异
    single_source = (
        tpl_path.is_file()
        and len(blocks) == 2
        and skill_text.count("```markdown") == 0
        and "## 要点" not in skill_text and "| 档 |" not in skill_text
        and "单条以 200 字以内为目标" not in skill_text
        and "references/note_template.md" in skill_text
        and "references/prompt_templates.md" in skill_text
        and prompt_text.count("```") == 0
        and "## 输出示例" not in prompt_text and "K-S" not in prompt_text
        and "## 知识笔记" not in prompt_text and "## 知识密集型" not in prompt_text
        and all(h in prompt_text for h in ("## 方法归纳", "## 问答模式", "## 长素材处理"))
        and "不套笔记模板" in prompt_text
    )

    # 2) 普通模板：默认结构 + 来源/限制；无要点/附录/生成/标签行强占位
    ordinary_must = [
        "# <原标题（去话题标签，不改写）>",
        "> <摘要：判断句，≤60 字，带对象或条件>",
        "## 01 <主题词>",
        "**来源**：<平台> · <作者> · <YYYY-MM-DD 发布日> · <链接>",
        "**限制**：<仅确有其事时写",
    ]
    ordinary_forbidden = ["## 要点", "## 附录", "素材与存疑", "**生成**", "定档", "标签行"]
    ordinary_rules = [
        "**默认结构**：原标题 → 摘要 → 按主题展开 → 来源 / 限制。",
        "可选内容（按需，不设最低字数、最低条数或最低节数）",
        "不重复正文",
        "| 视频 ≤5 分钟 / 图文 1–3 图 | 550 字 |",
        "| 视频 >5 且 ≤20 分钟 / 图文 4–9 图 | 900 字 |",
        "| 视频 >20 且 ≤60 分钟 / 图文 10–18 图 | 1250 字 |",
        "| 视频 >60 分钟 / 图文 >18 图 | 1600 字 |",
        "上限**计入**：摘要、可选要点、正文、行动；**不计**来源与限制说明",
        "不按内容类型取低侧或高侧，也不因图文正文长度自动升档",
        "优先删：铺垫 → 重复表述 → 次要例子；**不靠**删关键条件、数字或失败情况来压字数",
    ]
    ordinary_ok = (
        bool(ordinary)
        and all(m in ordinary for m in ordinary_must)
        and all(f not in ordinary for f in ordinary_forbidden)
        and all(r in tpl_text for r in ordinary_rules)
        and "## 速览" not in ordinary and "## 知识清单" not in ordinary
    )

    # 3) K 模板：默认直接知识清单、无速览占位；覆盖核对；无答案前缀/时间戳/档位
    k_must = [
        "## 知识清单",
        "### 01 <主题 / 章节（照原文分组，不写时间段；只有一个主题就删掉本行）>",
        "1. **<题目 / 术语（照原文，不改写；原文有编号就保留）>**",
        "   - <结论先行；多要点用 ①②③ 分点>",
        "   - 条件 / 易错：<适用条件、边界、反例、易错点；没有就删掉本行>",
        "   - 补充：<例子、推导、依据；没有就删掉本行>",
        "**来源**：<平台> · <作者> · <YYYY-MM-DD 发布日> · <链接>",
        "**覆盖核对**：原文可辨认 <M> 个单元，已覆盖 <C> 个；缺项及原因：",
    ]
    k_forbidden_block = ["## 速览", "答案：", "[mm:ss]", "≤80 字", "每点 ≤30 字", "**生成**", "附录"]
    k_rules = [
        "**知识密集型（K 类）**：只看**内容结构**",
        "不凭「课程」「教程」「第 N 讲」等标题或语速硬判",
        "**默认直接进知识清单**",
        "**速览（可选）**",
        "单条以 200 字以内为目标",
        "不删答案要点、关键公式、数字、条件和易错点",
        "**覆盖核对**：写「原文可辨认 M 个单元，已覆盖 C 个；缺项及原因」。M 按**原文独立单元**计，不能用输出条数代替",
        "先逐段列出原文可辨认的单元",
    ]
    k_ok = (
        bool(k_block)
        and all(m in k_block for m in k_must)
        and all(f not in k_block for f in k_forbidden_block)
        and all(r in tpl_text for r in k_rules)
        and "## 速览" in tpl_text and "转写拿不准的字词不引" in tpl_text
    )

    # 4) 共用规则与验收要求；删除旧规则残留
    shared_rules = [
        "## 四、两类共用规则",
        "发布日期缺失而用了整理日，在日期后明确标「（整理日）」",
        "**仅在确有其事时**写明；没有就删掉整行，不写「存疑：无」",
        "删掉固定「生成」行",
        "## 七、验收要求（写完逐项自检）",
        "总字数 ≤ 对应体量上限（摘要 + 可选要点 + 正文 + 行动；不含来源与限制）",
        "覆盖核对按原文独立单元计（M / C 不按输出条数）",
    ]
    stale = ["预计阅读", "分节字数配额", "500 字", "读完约", "K-S", "K-M", "K-L", "K-XL",
             "定档 K-", "收录核对", "素材与存疑", "## 附录"]
    shared_ok = (
        all(r in tpl_text for r in shared_rules)
        and all(s not in tpl_text for s in stale)
        and all(s not in skill_text for s in stale)
        and all(s not in prompt_text for s in stale)
    )

    # 5) Mermaid 插图规范（可选）：规则、骨架、色板与验收项
    mermaid_rules = [
        "## 六、Mermaid 插图（可选）",
        "**只在图能让原文中的关系更容易看懂时才画**",
        "放在对应段落之后，**每节最多 1 张**",
        "没有明确关系，或只是把段落换成几个色块，就不画，也不留占位",
        "每图 2–5 个内容节点",
        "先后顺序不等于因果，并列不等于分叉，也不等于层级",
        "不超过 16 字，不加「图题：」前缀",
        "粗体短标题＋一行白话说明",
        "说明不超过 20 字，不加句号",
        "只用 `flowchart`",
        'A("<b>短标题</b><br/>白话说明")',
        'A("短标题：白话说明")',
        "横排过宽时改成 `TB`",
        "linkStyle default stroke:#A8AEB8,stroke-width:1px",
        "不写 HTML 注释，默认不加 `%%{init}%%` 等配置指令",
        "### 骨架 A：对照 / 并列", "### 骨架 B：流程 / 因果", "### 骨架 C：循环 / 回路",
        "### 骨架 D：分叉 / 汇聚（可变为层级 / 组成）",
        "classDef good fill:#E6F4EC,stroke:#B7D8C4,color:#1F2328",
        "classDef bad fill:#FDECE8,stroke:#F2B8AE,color:#1F2328",
        "classDef blue fill:#E8EEFC,stroke:#B6C8EE,color:#1F2328",
        "classDef purple fill:#EFE9FB,stroke:#C9B8E8,color:#1F2328",
        "classDef apricot fill:#FBEFE2,stroke:#EBC9A6,color:#1F2328",
        "图是否比原段落更容易看清关系？",
    ]
    # 骨架代码块与色板块齐全（mermaid ×4 + text ×1），正文模板仍只有 2 个 markdown 块
    mermaid_fences = tpl_text.count("```mermaid") == 4 and tpl_text.count("```text") == 1
    mermaid_ok = (
        all(m in tpl_text for m in mermaid_rules)
        and "每节最多 1 张" in skill_text
        and "references/note_template.md`「Mermaid 插图」" in skill_text
        and mermaid_fences
        and "`~~~` 只用于排版，不表示关系" in tpl_text
        and "仅仅并列的项目用 A，不画成层级" in tpl_text
    )

    # 6) 笔记聚合（N:1）与增量更新：规则、模板落位与 SKILL / prompt_templates 入口
    n1_rules = [
        "## 五、笔记聚合（N:1）与增量更新",
        "输出**仅一篇**符合本规范的笔记",
        "**是否压缩按情况判断**：先看用户要求",
        "**保留为主**（默认）",
        "**压缩**（仅在用户要求精简、或来源高度重叠且篇幅明显冗余时）",
        "**标题与文件名**",
        "AI 按内容主题自行起名 `XX`",
        "保存为 `./XX.md`",
        "**来源**：逐份列出来源",
        "**覆盖核对（N:1 必写，普通 / K 类都写）**：逐份来源写 `来源 NN：原文 M 个单元，已覆盖 C 个`",
        "**增量更新规则**",
        "**笔记聚合（N:1）与增量更新**：只输出一篇；按来源逐份列出来源",
        "保留型不套四档上限、压缩型按档位",
    ]
    n1_ok = (
        all(r in tpl_text for r in n1_rules)
        and "## 已有笔记聚合（N:1）与增量更新" in skill_text
        and "ingest_notes.py" in skill_text and "--base" in skill_text
        and "按情况决定是否压缩" in skill_text and "少做知识压缩" not in skill_text
        and "## 笔记聚合（N:1）与增量更新" in prompt_text
        and "增量更新" in prompt_text and "由 AI 按主题自行起名 `XX`" in prompt_text
        and "笔记聚合（N:1）与增量更新" in skill_text
        and "少做知识压缩" not in tpl_text and "少做知识压缩" not in prompt_text
        and "少做知识压缩" not in readme and "少做知识压缩" not in readme_en
    )

    ok = single_source and ordinary_ok and k_ok and shared_ok and mermaid_ok and n1_ok
    check(
        "写作规范单一来源：模板/分类/字数/验收只在 note_template.md；SKILL.md 无重复模板；prompt_templates 只留差异；Mermaid 插图规范/骨架/色板齐全；笔记聚合 N:1 规则与入口齐全；旧规则清理齐全",
        ok,
        "single={0} ordinary={1} k={2} shared={3} mermaid={4} n1={5}; blocks={6}, K chars={7}".format(
            single_source, ordinary_ok, k_ok, shared_ok, mermaid_ok, n1_ok, len(blocks), len(k_block)),
    )


def test_work_notes():
    """内容作品灵感笔记：模板、精简后的参考（框架 / 指南），不另产结构化附件。"""
    skill_text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_en = (ROOT / "README_EN.md").read_text(encoding="utf-8")
    work_tpl_path = ROOT / "references" / "work_note_template.md"
    work_tpl = work_tpl_path.read_text(encoding="utf-8") if work_tpl_path.is_file() else ""
    blocks = _template_blocks(work_tpl)
    block = blocks[0] if blocks else ""

    # 1) D00–D15 十六节 + 来源与边界 + 四条验收
    d_headings = ["## D%02d " % i for i in range(16)]
    missing_d = [h for h in d_headings if h not in block]
    acceptance = ["1. **结构对**", "2. **证据对**", "3. **分量对**", "4. **以后能用**"]
    tpl_ok = (
        work_tpl_path.is_file()
        and len(blocks) == 1
        and "# 《作品名》-作者/导演" in block
        and "> <一句总发现" in block
        and not missing_d
        and "## 来源与边界" in block
        and all(a in work_tpl for a in acceptance)
        and "适用范围：小说、电影、剧集、动画、漫画" in work_tpl
        and "references/note_template.md" in work_tpl
        and "## D00 元信息与平台坐标" in work_tpl
        and "## D15 套路库存与原创转化" in work_tpl
        and "一页纸" not in work_tpl and "账本" not in work_tpl and "知识卡" not in work_tpl
    )
    check(
        "作品灵感笔记模板：D00–D15 十六节 + 来源与边界 + 四条验收；已去除一页纸 / 评分 / 账本 / 知识卡表述",
        tpl_ok,
        "blocks={0} D missing={1}".format(len(blocks), missing_d or "none"),
    )

    # 2) 精简后的参考（模板 / 框架 / 指南）；结构化附件与旧文件均已移除
    ref_names = ["work_note_template.md", "work_framework.md", "work_guides.md"]
    ref_texts = {name: (ROOT / "references" / name).read_text(encoding="utf-8")
                 for name in ref_names if (ROOT / "references" / name).is_file()}
    missing_files = [name for name in ref_names if name not in ref_texts]
    removed = [
        "references/01-framework.md", "references/02-genre-context.md",
        "references/03-source-adaptation.md", "references/04-scoring-quality.md",
        "references/05-schemas.md", "references/work_schemas.md",
        "assets/report_template.md", "assets/card_template.md", "assets/example_output.md",
        "assets/knowledge_pack_template.json", "assets/example_pack.json",
        "assets/work_templates.md", "assets/work_example_pack.json",
        "scripts/validate_pack.py",
    ]
    left = [n for n in removed if (ROOT / n).exists()]
    fw = ref_texts.get("work_framework.md", "")
    guides = ref_texts.get("work_guides.md", "")
    refs_ok = (
        not missing_files and not left
        and "# 作品参考：十六维拆解框架" in fw
        and "work_note_template.md" in fw
        and "work_guides.md" in fw
        and fw.count("**应提取的信息**：") == 16
        and fw.count("**对内容创作与知识库的价值**：") == 16
        and "可记录字段" not in fw and "snake_case" not in fw and "JSON" not in fw
        and "# 作品参考：类型语境、媒介取证与证据边界" in guides
        and "## 一、类型语境与判断口径" in guides
        and "## 二、媒介差异、抽样与影视转译" in guides
        and "## 三、证据、原创边界与合规" in guides
        and "### 1. 证据分级与写法" in guides
        and "### 2. 原创边界：可迁移与不可迁移" in guides
        and "换皮测试（必须做）" in guides
        and "### 4. 敏感与合规" in guides
        and all(tok not in guides for tok in ("评分锚点", "JSON", "账本", "知识卡", "S-xxx", "validate_pack", "迁移单"))
        and "work_note_template.md" in guides and "work_framework.md" in guides
    )
    check(
        "作品笔记参考精简后齐全：模板 / 框架 / 指南 3 个参考；字段字典、结构化模板、JSON 规范、校验脚本与旧拆分文件已移除",
        refs_ok,
        "missing={0} left={1}".format(missing_files or "none", left or "none"),
    )

    # 3) SKILL 双主线与作品主线入口；不再提结构化附件
    skill_ok = (
        "## 两条主线（先按任务分流）" in skill_text
        and "## 内容作品灵感笔记（D00–D15）" in skill_text
        and "references/work_note_template.md" in skill_text
        and "references/work_framework.md" in skill_text
        and "references/work_guides.md" in skill_text
        and "### 产出（内容作品）" in skill_text
        and "不另生成结构化报告、知识卡、评分、JSON 知识包或原创迁移单" in skill_text
        and "拆解这部作品" in skill_text
        and "长文通读工作法" in skill_text
        and "## 保存笔记（内容知识笔记）" in skill_text
        and "## 工作流程（内容知识笔记）" in skill_text
        and not any(n in skill_text for n in (
            "01-framework", "02-genre-context", "03-source-adaptation", "04-scoring-quality",
            "05-schemas", "work_schemas", "report_template", "card_template",
            "knowledge_pack_template", "work_templates", "work_example_pack",
            "validate_pack", "结构化拆解"))
    )
    check("SKILL.md 双主线：作品主线只引用精简后的 3 个参考，不再提供结构化报告 / 知识卡 / 评分 / JSON / 迁移单",
          skill_ok)

    # 4) 作品输出放当前工作目录下与笔记文件同名的文件夹（作品名-作者/导演），不再套 outputs/ 子目录
    work_path = "<作品名>-<作者/导演>/<作品名>-<作者/导演>.md"
    folder_ok = (
        work_path in skill_text
        and "输出文件夹与笔记文件同名" in skill_text
        and "`<作品名>-<作者/导演>/reading/batches/`" in skill_text
        and "用户指定目录时，在其下建同名文件夹存放" in skill_text
        and work_path in readme
        and "输出文件夹与文件同名" in readme
        and "`./<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`" in readme
        and "`<work>-<author/director>/<work>-<author/director>.md`" in readme_en
        and "folder named after the file" in readme_en
        and "**输出文件夹与笔记文件同名**：`<作品名>-<作者/导演>/<作品名>-<作者/导演>.md`" in work_tpl
        and not any(tok in skill_text + readme + readme_en + work_tpl for tok in (
            "work_id", "W-YYYYMMDD", "outputs/", "<work_id>_"))
    )
    check("作品输出到当前工作目录下的同名文件夹（<作品名>-<作者/导演>/<作品名>-<作者/导演>.md）；无 outputs/ 与旧 work_id 约定",
          folder_ok)


def test_download_commands_and_cookies():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import download
        import xhs_note
    finally:
        sys.path.pop(0)

    bili = "https://www.bilibili.com/video/BV1xx411c7BF"
    cmd_video = download.build_command(bili, "out", "video")[0]
    fmt = cmd_video[cmd_video.index("-f") + 1]
    cmd_1080 = download.build_command(bili, "out", "video", max_height=1080)[0]
    fmt_1080 = cmd_1080[cmd_1080.index("-f") + 1]
    cmd_browser = download.build_command(bili, "out", "subs", cookies_from_browser="chrome")[0]
    cmd_file = download.build_command(bili, "out", "subs", cookies_file="c.txt")[0]
    cmd_raw = download.build_command(bili, "out", "subs", cookie="a1=x")[0]

    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        ck = Path(tmp) / "cookies.txt"
        ck.write_text(
            "# Netscape HTTP Cookie File\n"
            ".xiaohongshu.com\tTRUE\t/\tFALSE\t0\tweb_session\tabc123\n"
            "#HttpOnly_.xiaohongshu.com\tTRUE\t/\tTRUE\t0\ta1\txyz789\n"
            ".bilibili.com\tTRUE\t/\tFALSE\t0\tSESSDATA\tbili\n",
            encoding="utf-8")
        header = xhs_note.cookie_header_from_file(ck)

    ok = (
        "height<=720" in fmt
        and "height<=1080" in fmt_1080
        and "--cookies-from-browser" in cmd_browser and "chrome" in cmd_browser
        and "--cookies" in cmd_file and "c.txt" in cmd_file
        and "--cookie" not in cmd_raw
        and header == "web_session=abc123; a1=xyz789"
    )
    check(
        "download 命令：视频默认 720p 上限 / --max-height 可调 / cookie 参数透传；小红书 cookies.txt 解析",
        ok,
        "fmt={0} header={1}".format(fmt, header),
    )


def test_expand_links():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import download
        import expand_links
        import utils
    finally:
        sys.path.pop(0)

    # 1) 链接形态识别
    mid = "3747567512849957"
    cases = [
        ("https://space.bilibili.com/" + mid, ("space", mid, "")),
        ("https://space.bilibili.com/" + mid + "/video?tid=0&pn=1&keyword=&order=pubdate", ("space", mid, "")),
        ("https://space.bilibili.com/" + mid + "/upload/video", ("space", mid, "")),
        ("https://space.bilibili.com/" + mid + "/lists/9748050?type=season", ("season", mid, "9748050")),
        ("https://space.bilibili.com/517327498/lists/2229877?type=series", ("series", "517327498", "2229877")),
        ("https://space.bilibili.com/517327498/lists/2229877", ("list", "517327498", "2229877")),
        ("https://space.bilibili.com/517327498/lists", ("lists", "517327498", "")),
        ("https://space.bilibili.com/" + mid + "/channel/collectiondetail?sid=9748050",
         ("season", mid, "9748050")),
        ("https://space.bilibili.com/517327498/channel/seriesdetail?sid=2229877&ctype=0",
         ("series", "517327498", "2229877")),
        ("https://space.bilibili.com/" + mid + "/favlist?fid=1", ("favlist", mid, "")),
        ("https://space.bilibili.com/" + mid + "/dynamic", ("unsupported", mid, "")),
    ]
    bad = []
    for url, want in cases:
        got = utils.parse_bilibili_container(url)
        got_tuple = (got.get("kind"), got.get("mid"), got.get("id")) if got else None
        if got_tuple != want:
            bad.append((url, got_tuple, want))
    none_ok = (
        utils.parse_bilibili_container("https://www.bilibili.com/video/BV1xx411c7BF") is None
        and utils.parse_bilibili_container(
            "https://www.xiaohongshu.com/explore/6411cf99000000001300b6d9") is None
        and utils.parse_bilibili_container("https://example.com/whatever") is None
    )
    check(
        "B站聚合链接识别：space / season / series / list / lists / favlist / unsupported；视频与其它平台为 None",
        not bad and none_ok,
        str(bad) if bad else "{0} cases".format(len(cases)),
    )

    # 2) download.py 拒绝聚合链接并指向 expand_links.py
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        res_space = download.download(
            "https://space.bilibili.com/" + mid + "/video", tmp / "out_space", mode="subs")
        res_season = download.download(
            "https://space.bilibili.com/" + mid + "/lists/9748050?type=season",
            tmp / "out_season", mode="subs")
        dl_ok = (
            res_space.get("success") is False
            and "UP 主空间链接" in str(res_space.get("error"))
            and "expand_links.py" in str(res_space.get("hint"))
            and not (tmp / "out_space").exists()
            and res_season.get("success") is False
            and "合集链接" in str(res_season.get("error"))
            and "expand_links.py" in str(res_season.get("hint"))
        )
    check("download.py 拒绝 UP 主 / 合集链接并指向 expand_links.py（不创建输出目录）",
          dl_ok, str(res_space.get("error"))[:44])

    # 3) WBI 签名 + cookies（--cookie / --cookies / --cookies-from-browser）
    mixin = expand_links.wbi_mixin_key(
        "7cd084941338484aae1ad9425b84077c", "4932caff0ff746eab6f01bf08b70ac45")
    query = expand_links.sign_wbi_query(
        {"mid": "123", "keyword": "a!b(c)'d*", "pn": 1}, mixin, now=1700000000)
    pairs = urllib.parse.parse_qsl(query)
    keys = [key for key, _ in pairs]
    wbi_params = dict(pairs)
    want_rid = hashlib.md5((query.split("&w_rid=")[0] + mixin).encode("utf-8")).hexdigest()
    wbi_ok = (
        len(mixin) == 32
        and keys[:-1] == sorted(keys[:-1]) and keys[-1] == "w_rid"
        and wbi_params.get("keyword") == "abcd"
        and wbi_params.get("wts") == "1700000000"
        and wbi_params.get("w_rid") == want_rid
    )

    cookies_ok = False
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        ck = tmp / "cookies.txt"
        ck.write_text(
            "# Netscape HTTP Cookie File\n"
            ".bilibili.com\tTRUE\t/\tTRUE\t0\tSESSDATA\tbili-sess\n"
            "#HttpOnly_.bilibili.com\tTRUE\t/\tTRUE\t0\tbili_jct\tbili-jct\n"
            ".xiaohongshu.com\tTRUE\t/\tFALSE\t0\tweb_session\txhs-sess\n",
            encoding="utf-8")
        from_file = expand_links.resolve_cookie_header(cookies_file=ck)
        from_str = expand_links.resolve_cookie_header(cookie="Cookie: SESSDATA=s1; buvid3=b1")
        orig_run, orig_which = expand_links.subprocess.run, expand_links.shutil.which

        class _Proc:
            returncode = 1
            stdout = ""
            stderr = "ERROR: not a valid URL"

        def fake_run(cmd, **kwargs):
            jar = Path(cmd[cmd.index("--cookies") + 1])
            jar.write_text("# Netscape HTTP Cookie File\n"
                           ".bilibili.com\tTRUE\t/\tTRUE\t0\tSESSDATA\tfrom-browser\n",
                           encoding="utf-8")
            return _Proc()

        expand_links.shutil.which = lambda name: "yt-dlp" if name == "yt-dlp" else None
        expand_links.subprocess.run = fake_run
        try:
            from_browser = expand_links.resolve_cookie_header(cookies_from_browser="chrome")
            expand_links.shutil.which = lambda name: None
            missing_msg = ""
            try:
                expand_links.resolve_cookie_header(cookies_from_browser="chrome")
            except expand_links.BiliLinkError as exc:
                missing_msg = str(exc) + "|" + exc.hint
        finally:
            expand_links.subprocess.run, expand_links.shutil.which = orig_run, orig_which
        cookies_ok = (
            from_file == "SESSDATA=bili-sess; bili_jct=bili-jct"
            and from_str == "SESSDATA=s1; buvid3=b1"
            and from_browser == "SESSDATA=from-browser"
            and "yt-dlp" in missing_msg and "--cookies" in missing_msg
        )
    check(
        "expand_links WBI 签名（排序 + 过滤 !'()* + w_rid）与 cookies（--cookie / --cookies / --cookies-from-browser）",
        wbi_ok and cookies_ok,
        "rid={0} cookies={1}".format(str(wbi_params.get("w_rid", ""))[:8], cookies_ok),
    )

    orig_get = expand_links._http_get_json

    def _archive(bvid, title, duration, pubdate, aid=1):
        return {"bvid": bvid, "title": title, "duration": duration,
                "pubdate": pubdate, "aid": aid}

    # 4) 合集 / 系列离线展开：分页、按发布时间排序、--order / --limit
    season_meta = {"season_id": 77, "mid": 1, "name": "合集·测试", "title": "测试", "total": 3}

    def fake_season(url, headers=None, timeout=20):
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path.endswith("/x/web-interface/card"):
            return {"code": 0, "data": {"card": {"name": "测试UP"}}}
        if parsed.path.endswith("/x/polymer/web-space/seasons_series_list"):
            return {"code": 0, "data": {"items_lists": {
                "page": {"page_num": 1, "page_size": 20, "total": 1},
                "seasons_list": [{"meta": {"season_id": 77, "mid": 1, "name": "合集·测试",
                                           "title": "测试", "total": 3}}],
                "series_list": [],
            }}}
        if parsed.path.endswith("/x/polymer/web-space/seasons_archives_list"):
            page = int(qs["page_num"][0])
            if page == 1:
                archives = [_archive("BV1000000002", "第二集", 120, 2000, 2),
                            _archive("BV1000000003", "第三集", 60, 3000, 3)]
                return {"code": 0, "data": {"meta": season_meta,
                                            "page": {"page_num": 1, "page_size": 2, "total": 3},
                                            "archives": archives}}
            return {"code": 0, "data": {"meta": season_meta,
                                        "page": {"page_num": 2, "page_size": 2, "total": 3},
                                        "archives": [_archive("BV1000000001", "第一集", 90, 1000, 1)]}}
        raise AssertionError("unexpected url: " + url)

    expand_links._http_get_json = fake_season
    try:
        season_res = expand_links.expand_bilibili_link(
            "https://space.bilibili.com/1/lists/77?type=season")
        season_desc = expand_links.expand_bilibili_link(
            "https://space.bilibili.com/1/lists/77?type=season", order="desc", limit=2)
        season_untyped = expand_links.expand_bilibili_link(
            "https://space.bilibili.com/1/lists/77")
    finally:
        expand_links._http_get_json = orig_get
    season_ok = (
        season_res.get("success") is True
        and season_res["source"]["kind"] == "season"
        and season_res["source"]["name"] == "合集·测试"
        and season_res["source"]["uploader"] == "测试UP"
        and season_res.get("count") == 3 and season_res.get("total") == 3
        and season_res.get("truncated") is False
        and [v["bvid"] for v in season_res["videos"]] == ["BV1000000001", "BV1000000002", "BV1000000003"]
        and [v["index"] for v in season_res["videos"]] == [1, 2, 3]
        and season_res["videos"][0]["url"] == "https://www.bilibili.com/video/BV1000000001"
        and season_res["videos"][0]["duration_text"] == "1:30"
        and season_res["videos"][0]["pubdate_text"] == "1970-01-01"
        and season_desc.get("count") == 2 and season_desc.get("truncated") is True
        and [v["bvid"] for v in season_desc["videos"]] == ["BV1000000003", "BV1000000002"]
        and season_untyped.get("success") is True
        and season_untyped["source"]["kind"] == "season"
        and season_untyped.get("count") == 3
    )

    def fake_series(url, headers=None, timeout=20):
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path.endswith("/x/series/series"):
            return {"code": 0, "data": {"meta": {
                "series_id": 88, "mid": 2, "name": "测试系列", "description": "d", "total": 2}}}
        if parsed.path.endswith("/x/series/archives"):
            assert qs.get("mid") == ["2"] and qs.get("series_id") == ["88"] and qs.get("pn") == ["1"]
            return {"code": 0, "data": {
                "page": {"num": 1, "size": 30, "total": 2},
                "archives": [_archive("BV2000000002", "下集", 40, 5000),
                             _archive("BV2000000001", "上集", 50, 4000)]}}
        if parsed.path.endswith("/x/web-interface/card"):
            return {"code": 0, "data": {"card": {"name": "系列UP"}}}
        raise AssertionError("unexpected url: " + url)

    expand_links._http_get_json = fake_series
    try:
        series_res = expand_links.expand_bilibili_link(
            "https://space.bilibili.com/2/lists/88?type=series")
    finally:
        expand_links._http_get_json = orig_get
    series_ok = (
        series_res.get("success") is True
        and series_res["source"]["kind"] == "series"
        and series_res["source"]["name"] == "测试系列"
        and series_res.get("count") == 2
        and [v["bvid"] for v in series_res["videos"]] == ["BV2000000001", "BV2000000002"]
    )
    check("expand_links 离线展开：合集分页 + 排序 + --order/--limit；系列",
          season_ok and series_ok, "season={0} series={1}".format(season_ok, series_ok))

    # 5) UP 主投稿（WBI + 匿名 buvid）：分页、字段解析、隐藏合集展开
    space_seen = {"requests": 0, "query": None, "headers": None}

    def fake_space(url, headers=None, timeout=20):
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path.endswith("/x/web-interface/nav"):
            return {"code": -101, "message": "账号未登录", "data": {"wbi_img": {
                "img_url": "https://i0.hdslb.com/bfs/wbi/7cd084941338484aae1ad9425b84077c.png",
                "sub_url": "https://i0.hdslb.com/bfs/wbi/4932caff0ff746eab6f01bf08b70ac45.png"}}}
        if parsed.path.endswith("/x/frontend/finger/spi"):
            return {"code": 0, "data": {"b_3": "B3VALUE", "b_4": "B4VALUE"}}
        if parsed.path.endswith("/x/space/wbi/arc/search"):
            space_seen["requests"] += 1
            space_seen["query"] = qs
            space_seen["headers"] = headers or {}
            return {"code": 0, "data": {
                "page": {"pn": 1, "ps": 30, "count": 2},
                "list": {"vlist": [
                    {"bvid": "BV1aaaaaaaa1", "aid": 11, "title": "新视频", "created": 2000,
                     "length": "1:02:03", "author": "投稿UP"},
                    {"bvid": "BV1bbbbbbbb1", "aid": 12, "title": "旧视频", "created": 1000,
                     "length": "10:00", "author": "投稿UP"},
                    {"title": "合集·隐藏", "author": "投稿UP", "mid": 3,
                     "meta": {"attribute": 156, "id": 99}},
                ]},
            }}
        if parsed.path.endswith("/x/polymer/web-space/seasons_archives_list"):
            assert qs.get("season_id") == ["99"]
            return {"code": 0, "data": {
                "meta": {"name": "合集·隐藏", "mid": 3, "total": 1},
                "page": {"page_num": 1, "page_size": 30, "total": 1},
                "archives": [_archive("BV3hidden001", "隐藏合集视频", 30, 3000)]}}
        raise AssertionError("unexpected url: " + url)

    expand_links._http_get_json = fake_space
    try:
        space_res = expand_links.expand_bilibili_link("https://space.bilibili.com/3/video")
    finally:
        expand_links._http_get_json = orig_get
    space_hdrs = space_seen["headers"] or {}
    space_qs = space_seen["query"] or {}
    space_ok = (
        space_res.get("success") is True
        and space_res["source"]["kind"] == "space"
        and space_res["source"]["uploader"] == "投稿UP"
        and space_res["source"]["total"] == 2
        and space_seen["requests"] == 1
        and [v["bvid"] for v in space_res["videos"]] == ["BV1bbbbbbbb1", "BV1aaaaaaaa1", "BV3hidden001"]
        and space_res["videos"][0]["duration"] == 600
        and space_res["videos"][1]["duration_text"] == "1:02:03"
        and space_res["videos"][2].get("from", {}).get("id") == "99"
        and bool(space_qs.get("w_rid")) and bool(space_qs.get("wts")) and bool(space_qs.get("dm_img_str"))
        and "buvid3=B3VALUE" in str(space_hdrs.get("Cookie", ""))
        and "space.bilibili.com/3/video" in str(space_hdrs.get("Referer", ""))
    )

    # 6) 合集与系列总览（/lists）：逐列表展开 + bvid 去重
    def fake_lists(url, headers=None, timeout=20):
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path.endswith("/x/polymer/web-space/seasons_series_list"):
            return {"code": 0, "data": {"items_lists": {
                "page": {"page_num": 1, "page_size": 20, "total": 2},
                "seasons_list": [{"meta": {"season_id": 11, "mid": 5, "name": "合集A", "title": "A", "total": 2}}],
                "series_list": [{"meta": {"series_id": 22, "mid": 5, "name": "系列B", "title": "B", "total": 2}}],
            }}}
        if parsed.path.endswith("/x/polymer/web-space/seasons_archives_list"):
            assert qs.get("season_id") == ["11"]
            return {"code": 0, "data": {
                "meta": {"name": "合集A", "title": "A", "mid": 5, "total": 2},
                "page": {"page_num": 1, "page_size": 30, "total": 2},
                "archives": [_archive("BV5aaaaaaa01", "A2", 10, 7000, 1),
                             _archive("BV5bbbbbbb01", "共享视频", 10, 1000, 2)]}}
        if parsed.path.endswith("/x/series/series"):
            return {"code": 0, "data": {"meta": {
                "series_id": 22, "mid": 5, "name": "系列B", "description": "", "total": 2}}}
        if parsed.path.endswith("/x/series/archives"):
            assert qs.get("series_id") == ["22"]
            return {"code": 0, "data": {
                "page": {"num": 1, "size": 30, "total": 2},
                "archives": [_archive("BV5bbbbbbb01", "共享视频", 10, 1000, 2),
                             _archive("BV5ccccccc01", "B2", 10, 8000, 3)]}}
        if parsed.path.endswith("/x/web-interface/card"):
            return {"code": 0, "data": {"card": {"name": "总览UP"}}}
        raise AssertionError("unexpected url: " + url)

    expand_links._http_get_json = fake_lists
    try:
        lists_res = expand_links.expand_bilibili_link("https://space.bilibili.com/5/lists")
    finally:
        expand_links._http_get_json = orig_get
    lists_ok = (
        lists_res.get("success") is True
        and lists_res["source"]["kind"] == "lists"
        and lists_res["source"]["uploader"] == "总览UP"
        and len(lists_res.get("lists", [])) == 2
        and lists_res.get("count") == 3
        and [v["bvid"] for v in lists_res["videos"]] == [
            "BV5bbbbbbb01", "BV5aaaaaaa01", "BV5ccccccc01"]
        and lists_res["videos"][0].get("from", {}).get("kind") == "season"
        and lists_res["videos"][2].get("from", {}).get("kind") == "series"
    )
    check("expand_links 离线展开：UP 主投稿（WBI+buvid、隐藏合集）与合集系列总览（去重）",
          space_ok and lists_ok, "space={0} lists={1}".format(space_ok, lists_ok))

    # 7) 风控（-352 / HTTP 412）与 -404 的报错和 hint
    def fake_risk(url, headers=None, timeout=20):
        parsed = urllib.parse.urlparse(url)
        if parsed.path.endswith("/x/web-interface/nav"):
            return {"code": 0, "data": {"wbi_img": {
                "img_url": "https://i0.hdslb.com/bfs/wbi/7cd084941338484aae1ad9425b84077c.png",
                "sub_url": "https://i0.hdslb.com/bfs/wbi/4932caff0ff746eab6f01bf08b70ac45.png"}}}
        if parsed.path.endswith("/x/frontend/finger/spi"):
            return {"code": 0, "data": {"b_3": "b3", "b_4": "b4"}}
        if parsed.path.endswith("/x/space/wbi/arc/search"):
            return {"code": -352, "message": "风控校验失败"}
        if parsed.path.endswith("/x/polymer/web-space/seasons_archives_list"):
            return {"code": -404, "message": "啥都木有"}
        raise AssertionError("unexpected url: " + url)

    expand_links._http_get_json = fake_risk
    try:
        risk_res = expand_links.expand_bilibili_link("https://space.bilibili.com/3/video")
        gone_res = expand_links.expand_bilibili_link(
            "https://space.bilibili.com/3/lists/404?type=season")
    finally:
        expand_links._http_get_json = orig_get

    orig_urlopen = expand_links.urllib.request.urlopen

    def fake_urlopen(request, timeout=20):
        raise urllib.error.HTTPError(
            getattr(request, "full_url", str(request)), 412, "Precondition Failed", {},
            io.BytesIO(b'{"code":-412,"message":"request was banned"}'))

    expand_links.urllib.request.urlopen = fake_urlopen
    http_err = None
    try:
        expand_links._http_get_json("https://api.bilibili.com/x/space/wbi/arc/search?x=1")
    except expand_links.BiliLinkError as exc:
        http_err = exc
    finally:
        expand_links.urllib.request.urlopen = orig_urlopen
    risk_ok = (
        risk_res.get("success") is False
        and "风控" in str(risk_res.get("error")) and "-352" in str(risk_res.get("error"))
        and "--cookies-from-browser" in str(risk_res.get("hint"))
        and "合集" in str(risk_res.get("hint"))
        and gone_res.get("success") is False
        and "合集不存在或已删除" in str(gone_res.get("error"))
        and http_err is not None and http_err.code == -412
        and "HTTP 412" in str(http_err) and "--cookies-from-browser" in http_err.hint
    )
    proc = run([sys.executable, SCRIPTS / "expand_links.py", "--url", "https://example.com/whatever"])
    try:
        cli_payload = parse_json_stdout(proc.stdout)
    except ValueError:
        cli_payload = {}
    cli_ok = (
        proc.returncode != 0 and cli_payload.get("success") is False
        and "不支持的链接" in str(cli_payload.get("error"))
    )
    check("expand_links 报错：投稿风控 -352 / HTTP 412 提示登录态与合集替代；合集 404；CLI 拒绝非聚合链接",
          risk_ok and cli_ok, "risk={0} cli={1}".format(risk_ok, cli_ok))


def test_batch_prepare():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import batch_prepare
    except Exception as exc:  # noqa: BLE001
        check("batch_prepare 可导入", False, "{0}: {1}".format(type(exc).__name__, exc))
        return

    # 1) clamp_workers / normalize_videos
    clamp_ok = (
        batch_prepare.clamp_workers(None, 10) == 3
        and batch_prepare.clamp_workers(3, 10) == 3
        and batch_prepare.clamp_workers(99, 10) == 8
        and batch_prepare.clamp_workers(3, 2) == 2
        and batch_prepare.clamp_workers("x", 10) == 3
        and batch_prepare.clamp_workers(0, 0) == 1
    )
    warns = []
    targets = batch_prepare.normalize_videos([
        "https://www.bilibili.com/video/BVok0000001",
        {"bvid": "BVok0000001", "title": "重复"},
        {"bvid": "BVshort0001", "url": "https://www.bilibili.com/video/BVshort0001",
         "title": "短字幕", "duration": 60},
        {"url": "https://www.bilibili.com/video/BVnosub001?p=1", "title": "无字幕",
         "from": {"kind": "series", "id": 7, "name": "测试系列"}},
        {"bvid": "BVaudioer1", "title": "音频失败"},
        {"bvid": "BVfail0001", "title": "抓取失败"},
        {"url": "https://www.xiaohongshu.com/explore/0123456789abcdef01234567", "title": "小红书"},
        {"url": "https://example.com/not-bilibili", "title": "非B站"},
        {"title": "没有 url 也没有 bvid"},
        None,
    ], warns)
    norm_ok = (
        [t["bvid"] for t in targets] == [
            "BVok0000001", "BVshort0001", "BVnosub001", "BVaudioer1", "BVfail0001"]
        and [t["index"] for t in targets] == [1, 2, 3, 4, 5]
        and targets[0]["url"] == "https://www.bilibili.com/video/BVok0000001"
        and targets[2]["url"] == "https://www.bilibili.com/video/BVnosub001?p=1"
        and targets[2]["from"]["name"] == "测试系列"
        and sum(1 for w in warns if "跳过重复视频：BVok0000001" in w) == 1
        and sum(1 for w in warns if "跳过非 B站视频链接" in w) == 2
    )

    # 2) load_links：文件 / 列表 / 失败与损坏的输入 / stdin（UTF-8 BOM 与 GBK 字节）
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        sample = {
            "success": True,
            "source": {"kind": "series", "mid": "1", "id": "7"},
            "videos": [{"bvid": "BVok0000001", "url": "https://www.bilibili.com/video/BVok0000001",
                        "title": "标题中文"}],
        }
        links_file = tmp / "links.json"
        links_file.write_text(json.dumps(sample, ensure_ascii=False), encoding="utf-8")
        loaded, src = batch_prepare.load_links(str(links_file))
        list_file = tmp / "list.json"
        list_file.write_text(json.dumps([{"url": "https://www.bilibili.com/video/BVok0000001"}]),
                             encoding="utf-8")
        loaded_list, src_list = batch_prepare.load_links(str(list_file))
        fail_file = tmp / "fail.json"
        fail_file.write_text(json.dumps({"success": False, "error": "B站接口返回 HTTP 412"},
                                        ensure_ascii=False), encoding="utf-8")
        empty_file = tmp / "empty.json"
        empty_file.write_text(json.dumps({"success": True, "videos": []}), encoding="utf-8")
        bad_file = tmp / "bad.json"
        bad_file.write_text("{not json", encoding="utf-8")
        errs = []
        for path in (fail_file, empty_file, bad_file, tmp / "missing.json"):
            try:
                batch_prepare.load_links(str(path))
                errs.append("")
            except ValueError as exc:
                errs.append(str(exc))
        old_stdin = batch_prepare.sys.stdin
        stdin_results = []
        try:
            for encoding in ("utf-8-sig", "gbk"):
                raw = json.dumps(sample, ensure_ascii=False).encode(encoding)
                batch_prepare.sys.stdin = type("FakeStdin", (), {"buffer": io.BytesIO(raw)})()
                vids, _ = batch_prepare.load_links("-")
                stdin_results.append(vids[0]["title"] == "标题中文")
        finally:
            batch_prepare.sys.stdin = old_stdin
    load_ok = (
        len(loaded) == 1 and src.get("kind") == "series" and loaded[0]["title"] == "标题中文"
        and len(loaded_list) == 1 and src_list is None
        and "expand_links 输出为失败" in errs[0] and "HTTP 412" in errs[0]
        and "没有 videos" in errs[1]
        and "不是有效 JSON" in errs[2]
        and "读取 links 文件失败" in errs[3]
        and stdin_results == [True, True]
    )
    check("batch_prepare 参数归一：并发上限 / 去重与非法链接跳过 / links 文件与 stdin（UTF-8 BOM、GBK）",
          clamp_ok and norm_ok and load_ok,
          "clamp={0} norm={1} load={2}".format(clamp_ok, norm_ok, load_ok))

    # 3) 并发准备 + 汇总：mock download.download，字幕提取用真实实现
    state = {"lock": threading.Lock(), "calls": [], "peak_subs": 0, "peak_audio": 0,
             "active_subs": 0, "active_audio": 0}
    ok_srt = (
        "1\n00:00:00,000 --> 00:00:04,000\n"
        + "这是一段用于验证批量准备的中文字幕内容，长度足够形成可用文本。" * 6 + "\n\n"
        "2\n00:01:30,000 --> 00:01:58,000\n"
        + "第二段字幕用于补足文本长度并检查覆盖率是否正确计算。" * 6 + "\n"
    )
    short_srt = "1\n00:00:00,000 --> 00:00:02,000\n太短了\n"

    def fake_download(url, output_dir, mode="subs", **kwargs):
        bvid = Path(output_dir).name
        key = "active_" + mode
        with state["lock"]:
            state["calls"].append((mode, bvid, dict(kwargs)))
            state[key] += 1
            state["peak_" + mode] = max(state["peak_" + mode], state[key])
        try:
            time.sleep(0.08)
            out = Path(output_dir)
            out.mkdir(parents=True, exist_ok=True)
            info_path = out / (bvid + "_p1.info.json")
            if mode == "subs":
                if bvid == "BVfail0001":
                    return {"success": False, "error": "yt-dlp 执行失败", "subtitle_files": [],
                            "info_json": None}
                meta = {"title": "标题-" + bvid, "uploader": "测试UP", "upload_date": "20240102",
                        "duration": 120, "id": bvid}
                info_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
                if bvid == "BVok0000001":
                    srt = out / (bvid + ".zh-Hans.srt")
                    srt.write_text(ok_srt, encoding="utf-8")
                    return {"success": True, "info_json": str(info_path), "subtitle_files": [str(srt)]}
                if bvid == "BVshort0001":
                    srt = out / (bvid + ".zh-Hans.srt")
                    srt.write_text(short_srt, encoding="utf-8")
                    return {"success": True, "info_json": str(info_path), "subtitle_files": [str(srt)]}
                return {"success": False, "info_json": str(info_path), "subtitle_files": [],
                        "error": "该视频没有可用字幕（info.json 已保存），请改用 --audio 转写"}
            if mode == "audio":
                if bvid == "BVaudioer1":
                    return {"success": False, "error": "音频下载失败或输出为空", "audio_files": []}
                audio = out / (bvid + ".m4a")
                audio.write_bytes(b"fake-audio")
                return {"success": True, "audio_files": [str(audio)]}
            raise AssertionError("unexpected mode: " + mode)
        finally:
            with state["lock"]:
                state[key] -= 1

    orig_download = batch_prepare.download.download
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        work_root = tmp / "work"
        progress = []
        batch_prepare.download.download = fake_download
        try:
            entries = batch_prepare.prepare_batch(
                targets, work_root=str(work_root), workers=3,
                download_kwargs={"sub_langs": None, "cookies_file": None, "cookies_from_browser": None},
                on_progress=lambda e: progress.append((e["bvid"], e["verdict"], e.get("error"))))
            payload = batch_prepare.summarize(entries, str(work_root), workers=3, skip_audio=False,
                                              source={"kind": "series", "id": 7}, warnings=warns)
            calls_full = list(state["calls"])
            state["calls"].clear()
            entries_skip = batch_prepare.prepare_batch(
                targets, work_root=str(tmp / "work_skip"), workers=2, skip_audio=True)
            payload_skip = batch_prepare.summarize(
                entries_skip, str(tmp / "work_skip"), workers=2, skip_audio=True)
            calls_skip = list(state["calls"])
        finally:
            batch_prepare.download.download = orig_download

        ok_entry = entries[0]
        short_entry = entries[1]
        nosub_entry = entries[2]
        audio_fail_entry = entries[3]
        fail_entry = entries[4]
        audio_bvids = sorted(b for (mode, b, _) in calls_full if mode == "audio")
        entries_ok = (
            [e["bvid"] for e in entries] == [t["bvid"] for t in targets]
            and ok_entry["verdict"] == "ok" and ok_entry["needs_transcription"] is False
            and ok_entry["uploader"] == "测试UP" and ok_entry["upload_date"] == "20240102"
            and ok_entry["char_count"] and ok_entry["char_count"] > 300
            and ok_entry["transcript"] and Path(ok_entry["transcript"]).is_file()
            and "[00:00:00]" in Path(ok_entry["transcript"]).read_text(encoding="utf-8")
            and ok_entry["audio_files"] == []
            and str(short_entry["verdict"]).startswith("insufficient")
            and short_entry["needs_transcription"] is True
            and short_entry["transcript"] and Path(short_entry["transcript"]).is_file()
            and short_entry["audio_files"] == [str(work_root / "BVshort0001" / "BVshort0001.m4a")]
            and short_entry["transcribe_output"] == str(work_root / "BVshort0001" / "transcript.txt")
            and nosub_entry["verdict"] == "insufficient: 无字幕"
            and nosub_entry["needs_transcription"] is True
            and len(nosub_entry["audio_files"]) == 1
            and audio_fail_entry["verdict"] == "insufficient: 无字幕"
            and audio_fail_entry["error"] == "音频下载失败或输出为空"
            and audio_fail_entry["audio_error"] == "音频下载失败或输出为空"
            and audio_fail_entry["audio_files"] == []
            and fail_entry["verdict"] == "insufficient: 抓取失败"
            and fail_entry["error"] == "yt-dlp 执行失败"
            and audio_bvids == ["BVaudioer1", "BVnosub001", "BVshort0001"]
            and state["peak_subs"] == 3 and state["peak_audio"] == 3
            and len(progress) == 8
        )
        jobs = payload.get("transcribe_jobs") or []
        payload_ok = (
            payload.get("success") is True
            and payload.get("count") == 5 and payload.get("ready") == 1
            and payload.get("need_transcription") == 2 and payload.get("audio_ready") == 2
            and payload.get("failed") == 2 and payload.get("workers") == 3
            and payload.get("skip_audio") is False
            and payload.get("source") == {"kind": "series", "id": 7}
            and payload.get("warnings") == warns
            and [j["bvid"] for j in jobs] == ["BVshort0001", "BVnosub001"]
            and jobs[0]["input_dir"] == str(work_root / "BVshort0001")
            and jobs[0]["output"] == str(work_root / "BVshort0001" / "transcript.txt")
            and len(payload.get("videos") or []) == 5
            and payload["videos"][2].get("from", {}).get("name") == "测试系列"
            and "from" not in payload["videos"][0]
            and payload["videos"][3].get("audio_error") == "音频下载失败或输出为空"
            and "audio_error" not in payload["videos"][0]
        )
        check("batch_prepare 并发准备：线程池并发（峰值=workers）、阶段 2 音频并发、verdict 判定与 transcribe_jobs 汇总",
              entries_ok and payload_ok,
              "entries={0} payload={1} peak_subs={2} peak_audio={3}".format(
                  entries_ok, payload_ok, state["peak_subs"], state["peak_audio"]))

        skip_jobs = payload_skip.get("transcribe_jobs") or []
        skip_ok = (
            calls_skip and all(mode == "subs" for (mode, _, _) in calls_skip)
            and len(calls_skip) == 5
            and all(e["audio_files"] == [] for e in entries_skip)
            and payload_skip.get("success") is True
            and payload_skip.get("skip_audio") is True
            and payload_skip.get("ready") == 1 and payload_skip.get("need_transcription") == 3
            and payload_skip.get("audio_ready") == 0 and payload_skip.get("failed") == 1
            and skip_jobs == []
        )
        check("batch_prepare --skip-audio：只抓字幕并给 verdict，不下载音频、不产生 transcribe_jobs",
              skip_ok, "calls={0} audio_ready={1} failed={2}".format(
                  len(calls_skip), payload_skip.get("audio_ready"), payload_skip.get("failed")))

    # 4) cookies 文件：每个任务用临时副本，原文件不被 yt-dlp 回写、临时文件退出即删
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        cookie_src = tmp / "cookies.txt"
        cookie_text = "# Netscape HTTP Cookie File\n.example.com\tTRUE\t/\tFALSE\t0\tk\tv\n"
        cookie_src.write_text(cookie_text, encoding="utf-8")
        seen = []

        def cookie_download(url, output_dir, mode="subs", **kwargs):
            ck = kwargs.get("cookies_file")
            bvid = Path(output_dir).name
            out = Path(output_dir)
            out.mkdir(parents=True, exist_ok=True)
            with state["lock"]:
                seen.append((mode, bvid, ck,
                             Path(ck).read_text(encoding="utf-8") if ck and Path(ck).is_file() else None))
            if ck and Path(ck).is_file():
                with open(ck, "a", encoding="utf-8") as fh:
                    fh.write("# written-back-by-yt-dlp\n")
            info_path = out / (bvid + "_p1.info.json")
            if mode == "subs":
                info_path.write_text(json.dumps({"title": "t", "duration": 10}), encoding="utf-8")
                return {"success": False, "info_json": str(info_path), "subtitle_files": [],
                        "error": "该视频没有可用字幕（info.json 已保存），请改用 --audio 转写"}
            audio = out / (bvid + ".m4a")
            audio.write_bytes(b"x")
            return {"success": True, "audio_files": [str(audio)]}

        batch_prepare.download.download = cookie_download
        try:
            ck_targets = batch_prepare.normalize_videos([
                "https://www.bilibili.com/video/BVck00000001",
                "https://www.bilibili.com/video/BVck00000002",
            ])
            batch_prepare.prepare_batch(ck_targets, work_root=str(tmp / "work"), workers=2,
                                        download_kwargs={"cookies_file": str(cookie_src)})
        finally:
            batch_prepare.download.download = orig_download
        temp_paths = [ck for (_, _, ck, _) in seen]
        subs_paths = [ck for (mode, _, ck, _) in seen if mode == "subs"]
        cookies_ok = (
            len(seen) == 4
            and len(subs_paths) == 2 and len(set(subs_paths)) == 2
            and all(ck and Path(ck).name.startswith("content-digest_ck_") for ck in temp_paths)
            and all(str(Path(ck).resolve()) != str(cookie_src.resolve()) for ck in temp_paths)
            and all(text == cookie_text for (_, _, _, text) in seen)
            and cookie_src.read_text(encoding="utf-8") == cookie_text
            and not any(Path(ck).exists() for ck in temp_paths)
        )
        check("batch_prepare cookies 隔离：每任务临时副本、原文件不被回写、临时文件已清理",
              cookies_ok, "calls={0} leaked={1}".format(
                  len(seen), [ck for ck in temp_paths if Path(ck).exists()]))

    # 5) 全部失败：success False + error/hint；空目标
    def fail_download(url, output_dir, mode="subs", **kwargs):
        return {"success": False, "error": "模拟失败", "subtitle_files": [], "info_json": None}

    batch_prepare.download.download = fail_download
    try:
        fail_entries = batch_prepare.prepare_batch(
            batch_prepare.normalize_videos(["https://www.bilibili.com/video/BVdead00001"]),
            work_root=str(Path(tempfile.gettempdir()) / "content-digest_never_created"), workers=2)
        fail_payload = batch_prepare.summarize(fail_entries, ".content-digest", workers=2, skip_audio=True)
        empty_entries = batch_prepare.prepare_batch([], work_root=".content-digest")
    finally:
        batch_prepare.download.download = orig_download
    all_fail_ok = (
        fail_payload.get("success") is False
        and "所有视频都准备失败" in str(fail_payload.get("error"))
        and bool(fail_payload.get("hint"))
        and fail_payload.get("failed") == 1 and fail_payload.get("transcribe_jobs") == []
        and empty_entries == []
    )
    check("batch_prepare 全部失败：success False + error/hint，空目标返回空列表", all_fail_ok,
          "error={0}".format(fail_payload.get("error")))

    # 6) CLI 主流程（进程内调用 main，mock expand_links 与 download）
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        orig_expand = batch_prepare.expand_links.expand_bilibili_link
        orig_resolve = batch_prepare.expand_links.resolve_cookie_header
        expand_calls = []

        def fake_expand(url, order="asc", limit=0, cookie_header="", warnings=None):
            expand_calls.append({"url": url, "order": order, "limit": limit,
                                 "cookie_header": cookie_header})
            if "fail" in url:
                return {"success": False, "error": "B站接口返回 HTTP 412（请求被拦截，触发风控）",
                        "hint": "加 --cookies-from-browser chrome 重试", "source": {"kind": "space"}}
            return {"success": True, "source": {"kind": "series", "id": "7", "uploader": "UP"},
                    "count": 1, "total": 1, "truncated": False, "warnings": ["展开提示"],
                    "videos": [{"index": 1, "bvid": "BVcli000001", "title": "CLI 视频",
                                "url": "https://www.bilibili.com/video/BVcli000001", "duration": 30}]}

        def simple_download(url, output_dir, mode="subs", **kwargs):
            out = Path(output_dir)
            out.mkdir(parents=True, exist_ok=True)
            bvid = out.name
            meta = out / (bvid + "_p1.info.json")
            meta.write_text(json.dumps({"title": "CLI 视频", "duration": 30}), encoding="utf-8")
            return {"success": False, "info_json": str(meta), "subtitle_files": [],
                    "error": "该视频没有可用字幕（info.json 已保存），请改用 --audio 转写"}

        batch_prepare.expand_links.expand_bilibili_link = fake_expand
        batch_prepare.expand_links.resolve_cookie_header = lambda **kw: "SESSDATA=x"
        batch_prepare.download.download = simple_download
        argv_backup = sys.argv

        def invoke(argv):
            out_buf, err_buf = io.StringIO(), io.StringIO()
            code = None
            sys.argv = ["batch_prepare.py"] + argv
            try:
                with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                    batch_prepare.main()
            except SystemExit as exc:
                code = exc.code
            return code, out_buf.getvalue(), err_buf.getvalue()

        try:
            code_ok, out_ok, err_ok = invoke([
                "--url", "https://space.bilibili.com/1/lists/7?type=series",
                "--work-root", str(tmp / "work"), "--order", "desc", "--limit", "1",
                "--skip-audio", "--workers", "1"])
            code_fail, out_fail, _ = invoke([
                "--url", "https://space.bilibili.com/fail/video", "--work-root", str(tmp / "work2")])
        finally:
            sys.argv = argv_backup
            batch_prepare.expand_links.expand_bilibili_link = orig_expand
            batch_prepare.expand_links.resolve_cookie_header = orig_resolve
            batch_prepare.download.download = orig_download
        try:
            cli_ok_payload = json.loads(out_ok)
        except ValueError:
            cli_ok_payload = {}
        try:
            cli_fail_payload = json.loads(out_fail)
        except ValueError:
            cli_fail_payload = {}
        cli_ok = (
            code_ok == 0 and cli_ok_payload.get("success") is True
            and cli_ok_payload.get("count") == 1 and cli_ok_payload.get("ready") == 0
            and cli_ok_payload.get("need_transcription") == 1
            and cli_ok_payload.get("source", {}).get("kind") == "series"
            and cli_ok_payload["videos"][0]["bvid"] == "BVcli000001"
            and cli_ok_payload["videos"][0]["uploader"] == ""  # simple_download 的 info 没有 uploader
            and "展开提示" in (cli_ok_payload.get("warnings") or [])
            and "[prepare] BVcli000001" in err_ok
            and expand_calls and expand_calls[0]["order"] == "desc"
            and expand_calls[0]["limit"] == 1 and expand_calls[0]["cookie_header"] == "SESSDATA=x"
            and code_fail == 1 and cli_fail_payload.get("success") is False
            and "HTTP 412" in str(cli_fail_payload.get("error"))
            and "--cookies-from-browser" in str(cli_fail_payload.get("hint"))
        )
        check("batch_prepare CLI --url：展开→准备→汇总，透传 order/limit/cookies；展开失败退出 1",
              cli_ok, "code_ok={0} code_fail={1} expand={2}".format(code_ok, code_fail, expand_calls[:1]))

        # 7) CLI 错误路径（子进程）
        good_links = tmp / "good.json"
        good_links.write_text(json.dumps({"success": True, "videos": [
            {"bvid": "BVcli000001", "url": "https://www.bilibili.com/video/BVcli000001"}]}), encoding="utf-8")
        bad_links = tmp / "bad.json"
        bad_links.write_text(json.dumps({"success": False, "error": "B站接口返回 HTTP 412"},
                                        ensure_ascii=False), encoding="utf-8")
        proc_bad = run([sys.executable, SCRIPTS / "batch_prepare.py", "--links", bad_links])
        proc_missing = run([sys.executable, SCRIPTS / "batch_prepare.py", "--links", tmp / "nope.json"])
        proc_cookies = run([sys.executable, SCRIPTS / "batch_prepare.py", "--links", good_links,
                            "--cookies", tmp / "missing_cookies.txt"])
        try:
            p_bad = parse_json_stdout(proc_bad.stdout)
            p_missing = parse_json_stdout(proc_missing.stdout)
            p_cookies = parse_json_stdout(proc_cookies.stdout)
        except ValueError:
            p_bad = p_missing = p_cookies = {}
        cli_err_ok = (
            proc_bad.returncode != 0 and p_bad.get("success") is False
            and "expand_links 输出为失败" in str(p_bad.get("error"))
            and proc_missing.returncode != 0 and p_missing.get("success") is False
            and "读取 links 文件失败" in str(p_missing.get("error"))
            and proc_cookies.returncode != 0 and p_cookies.get("success") is False
            and "cookies 文件不存在" in str(p_cookies.get("error"))
        )
        check("batch_prepare CLI 错误路径：失败 links / 缺失文件 / 缺失 cookies 文件", cli_err_ok,
              "rc={0}/{1}/{2}".format(proc_bad.returncode, proc_missing.returncode, proc_cookies.returncode))


def test_login_check():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import login_check
    except Exception as exc:  # noqa: BLE001
        check("login_check 可导入", False, "{0}: {1}".format(type(exc).__name__, exc))
        return

    # 1) 三种 cookies 输入格式 + 规范化保存（只保留 B站域）
    netscape_text = (
        "# Netscape HTTP Cookie File\n"
        ".bilibili.com\tTRUE\t/\tFALSE\t0\tSESSDATA\tSECRET_SESS_1\n"
        "#HttpOnly_.bilibili.com\tTRUE\t/\tTRUE\t0\tbili_jct\tSECRET_JCT_2\n"
        ".example.com\tTRUE\t/\tFALSE\t0\tother\tNOPE\n"
    )
    json_text = json.dumps([
        {"name": "SESSDATA", "value": "SECRET_SESS_1", "domain": ".bilibili.com", "path": "/",
         "secure": True, "expirationDate": 1900000000},
        {"name": "DedeUserID", "value": "SECRET_UID_3", "domain": ".bilibili.com"},
        {"name": "x", "value": "y", "domain": ".example.com"},
    ])
    header_text = "Cookie: SESSDATA=SECRET_SESS_1; bili_jct=SECRET_JCT_2"
    n_items = login_check.parse_cookies_text(netscape_text, "netscape")
    j_items = login_check.parse_cookies_text(json_text, "json")
    h_items = login_check.parse_cookies_text(header_text, "header")
    bad_errs = []
    for text in ("", "# Netscape HTTP Cookie File\n.example.com\tTRUE\t/\tFALSE\t0\ta\tb\n", "not a cookie"):
        try:
            login_check.parse_cookies_text(text, "bad")
            bad_errs.append("")
        except ValueError as exc:
            bad_errs.append(str(exc))
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        saved = tmp / "assets" / "cookies" / "bilibili.txt"
        saved_to = login_check.save_netscape(str(saved), n_items)
        saved_text = saved.read_text(encoding="utf-8") if saved.is_file() else ""
        reloaded = login_check.parse_cookies_text(saved_text, "reload")
    parse_save_ok = (
        login_check.cookie_header(n_items) == "SESSDATA=SECRET_SESS_1; bili_jct=SECRET_JCT_2"
        and login_check.cookie_header(j_items) == "SESSDATA=SECRET_SESS_1; DedeUserID=SECRET_UID_3"
        and login_check.cookie_header(h_items) == "SESSDATA=SECRET_SESS_1; bili_jct=SECRET_JCT_2"
        and [i["name"] for i in n_items] == ["SESSDATA", "bili_jct"]
        and [i["name"] for i in j_items] == ["SESSDATA", "DedeUserID"]
        and "内容为空" in bad_errs[0]
        and "没有解析到 B站 cookies" in bad_errs[1]
        and "没有解析到 B站 cookies" in bad_errs[2]
        and saved_to == str(saved)
        and saved_text.startswith("# Netscape HTTP Cookie File")
        and ".bilibili.com\tTRUE\t/\tFALSE\t0\tSESSDATA\tSECRET_SESS_1" in saved_text
        and ".example.com" not in saved_text and "NOPE" not in saved_text
        and [i["name"] for i in reloaded] == ["SESSDATA", "bili_jct"]
    )
    check("login_check 解析 cookies：Netscape / 扩展 JSON / Cookie 头；规范化保存只保留 B站域",
          parse_save_ok, "bad_rejected={0}/3".format(len([e for e in bad_errs if e])))

    # 2) 登录态校验 nav + 投稿接口实测（离线 mock）；3) CLI 端到端
    orig_http = login_check.expand_links._http_get_json

    def fake_http(url, headers=None, timeout=None):
        cookie = (headers or {}).get("Cookie", "")
        path = urllib.parse.urlparse(url).path
        if path.endswith("/x/web-interface/nav"):
            wbi = {
                "img_url": "https://i0.hdslb.com/bfs/wbi/7cd084941338484aae1ad9425b84077c.png",
                "sub_url": "https://i0.hdslb.com/bfs/wbi/4932caff0ff746eab6f01bf08b70ac45.png"}
            if "SESSDATA=SECRET_SESS_1" in cookie:
                return {"code": 0, "data": {
                    "isLogin": True, "uname": "测试用户", "mid": 12345, "wbi_img": wbi}}
            # 真实接口未登录时 code=-101 但 data 里仍有 wbi_img
            return {"code": -101, "message": "账号未登录",
                    "data": {"isLogin": False, "wbi_img": wbi}}
        if path.endswith("/x/frontend/finger/spi"):
            return {"code": 0, "data": {"b_3": "b3", "b_4": "b4"}}
        if path.endswith("/x/space/wbi/arc/search"):
            if "SESSDATA=SECRET_SESS_1" in cookie:
                return {"code": 0, "data": {"page": {"count": 2, "ps": 30, "pn": 1}, "list": {"vlist": [
                    {"bvid": "BVlogin0001", "aid": 1, "title": "登录后视频A", "created": 1700000000,
                     "length": "01:02:03", "author": "测试UP", "meta": {}},
                    {"bvid": "BVlogin0002", "aid": 2, "title": "登录后视频B", "created": 1700000100,
                     "length": "00:10", "author": "测试UP", "meta": {}},
                ]}}}
            return {"code": -352, "message": "风控校验失败"}
        if path.endswith("/x/web-interface/card"):
            return {"code": 0, "data": {"card": {"name": "测试UP"}}}
        raise AssertionError("unexpected url: " + url)

    login_check.expand_links._http_get_json = fake_http
    try:
        login_ok = login_check.check_login("SESSDATA=SECRET_SESS_1; bili_jct=SECRET_JCT_2")
        login_bad = login_check.check_login("foo=bar")
        probe_ok = login_check.probe_space("123", "SESSDATA=SECRET_SESS_1; bili_jct=SECRET_JCT_2", pages=1)
        probe_anon = login_check.probe_space("123", "", pages=1)
        with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
            tmp = Path(tmp)
            export_json = tmp / "exported.json"
            export_json.write_text(json_text, encoding="utf-8")
            save_path = tmp / "saved" / "bilibili.txt"
            buf_ok = io.StringIO()
            with contextlib.redirect_stdout(buf_ok):
                rc_ok = login_check.main(["--cookies", str(export_json), "--test-space", "123",
                                          "--compare-anonymous", "--save", str(save_path)])
            out_ok = json.loads(buf_ok.getvalue())
            saved_text = save_path.read_text(encoding="utf-8") if save_path.is_file() else ""
            buf_bad = io.StringIO()
            with contextlib.redirect_stdout(buf_bad):
                rc_bad = login_check.main(["--cookie", "foo=bar", "--test-space",
                                           "https://space.bilibili.com/123/video", "--no-save"])
            out_bad = json.loads(buf_bad.getvalue())
            proc_missing = run([sys.executable, SCRIPTS / "login_check.py", "--cookies", tmp / "nope.txt"])
            try:
                out_missing = parse_json_stdout(proc_missing.stdout)
            except ValueError:
                out_missing = {}

        pw_items = login_check.cookie_items_from_playwright([
            {"name": "SESSDATA", "value": "SECRET_SESS_1", "domain": ".bilibili.com", "path": "/",
             "expires": 1900000000, "secure": True, "httpOnly": True},
            {"name": "buvid3", "value": "SECRET_B3", "domain": ".bilibili.com", "path": "/",
             "expires": -1, "secure": False, "httpOnly": False},
            {"name": "other", "value": "X", "domain": ".example.com", "path": "/",
             "expires": -1, "secure": False, "httpOnly": False},
            {"name": "SESSDATA", "value": "dup", "domain": ".bilibili.com", "path": "/"},
        ])
        orig_browser_export = login_check.browser_login_export
        login_check.browser_login_export = (
            lambda profile_dir=None, timeout=300, on_status=None, browser_order=("msedge", "chrome"): {
                "items": pw_items, "channel": "msedge", "profile": "/tmp/profile",
                "reused": True, "waited_seconds": 0.0})
        try:
            with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp_login:
                save_login = Path(tmp_login) / "bilibili.txt"
                buf_login = io.StringIO()
                with contextlib.redirect_stdout(buf_login), contextlib.redirect_stderr(io.StringIO()):
                    rc_login = login_check.main(["--login", "--save", str(save_login)])
                out_login = json.loads(buf_login.getvalue())
                saved_login = save_login.read_text(encoding="utf-8") if save_login.is_file() else ""
        finally:
            login_check.browser_login_export = orig_browser_export
    finally:
        login_check.expand_links._http_get_json = orig_http

    mock_ok = (
        login_ok.get("ok") is True and login_ok.get("is_login") is True
        and login_ok.get("uname") == "测试用户" and login_ok.get("mid") == 12345
        and login_bad.get("ok") is False and login_bad.get("is_login") is False
        and login_bad.get("code") == -101
        and probe_ok.get("ok") is True and probe_ok.get("total") == 2
        and probe_ok.get("videos_fetched") == 2 and probe_ok.get("uploader") == "测试UP"
        and probe_ok["sample"][0]["bvid"] == "BVlogin0001"
        and probe_anon.get("ok") is False and probe_anon.get("code") == -352
        and "--cookies" in str(probe_anon.get("hint"))
    )
    check("login_check 登录态校验 nav（isLogin / uname / mid）与投稿接口实测（有登录态成功；匿名 -352）",
          mock_ok, "login_ok={0} probe_ok={1} anon_code={2}".format(
              login_ok.get("ok"), probe_ok.get("ok"), probe_anon.get("code")))

    dump_ok = json.dumps(out_ok, ensure_ascii=False)
    dump_bad = json.dumps(out_bad, ensure_ascii=False)
    cli_ok = (
        rc_ok == 0 and out_ok.get("success") is True
        and out_ok.get("cookie_source") == "file"
        and out_ok.get("has_sessdata") is True and out_ok.get("has_dedeuserid") is True
        and out_ok.get("has_bili_jct") is False
        and out_ok.get("cookie_names") == ["DedeUserID", "SESSDATA"]
        and out_ok.get("saved_to") == str(save_path)
        and "SECRET_SESS_1" in saved_text and "SECRET_UID_3" in saved_text
        and "SECRET_" not in dump_ok
        and out_ok.get("space_probe", {}).get("ok") is True
        and out_ok.get("space_probe", {}).get("videos_fetched") == 2
        and out_ok.get("anonymous_probe", {}).get("ok") is False
        and out_ok.get("anonymous_probe", {}).get("code") == -352
        and rc_bad == 1 and out_bad.get("success") is False
        and out_bad.get("saved_to") is None
        and out_bad.get("login", {}).get("is_login") is False
        and out_bad.get("space_probe", {}).get("skipped") is True
        and "foo=bar" not in dump_bad
        and proc_missing.returncode == 1 and out_missing.get("success") is False
        and "cookies 文件不存在" in str(out_missing.get("error"))
    )
    check("login_check CLI：导入 JSON → 校验 → 实测 → 保存；无效登录态跳过实测；输出不含 cookie 值；缺文件报错",
          cli_ok, "rc_ok={0} rc_bad={1} saved={2}".format(rc_ok, rc_bad, bool(saved_text)))

    dump_login = json.dumps(out_login, ensure_ascii=False)
    login_auto_ok = (
        [i["name"] for i in pw_items] == ["SESSDATA", "buvid3"]
        and pw_items[1]["expires"] == 0
        and login_check.cookie_header(pw_items) == "SESSDATA=SECRET_SESS_1; buvid3=SECRET_B3"
        and rc_login == 0 and out_login.get("success") is True
        and out_login.get("cookie_source") == "browser-login:msedge"
        and out_login.get("browser_login", {}).get("reused") is True
        and out_login.get("saved_to") == str(save_login)
        and "SECRET_SESS_1" in saved_login and "SECRET_" not in dump_login
        and out_login.get("login", {}).get("is_login") is True
    )
    check("login_check --login 自动化：Playwright cookie 转换（过滤非 B站域、expires<0→0、按名去重）→ 自动保存与校验，输出不含 cookie 值",
          login_auto_ok, "rc_login={0} source={1}".format(rc_login, out_login.get("cookie_source")))


def _make_minimal_pdf(text):
    content = ("BT /F1 18 Tf 72 720 Td (" + text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj ET").encode("latin-1")
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream",
    ]
    pdf = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objs, 1):
        offsets.append(len(pdf))
        pdf += ("%d 0 obj\n" % i).encode() + obj + b"\nendobj\n"
    xref = len(pdf)
    pdf += ("xref\n0 %d\n" % (len(objs) + 1)).encode() + b"0000000000 65535 f \n"
    for off in offsets:
        pdf += ("%010d 00000 n \n" % off).encode()
    pdf += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)).encode()
    return pdf


def test_ingest_notes():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import ingest_notes
    except Exception as exc:  # noqa: BLE001
        check("ingest_notes 可导入", False, "{0}: {1}".format(type(exc).__name__, exc))
        return

    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        notes = tmp / "notes"
        (notes / "sub").mkdir(parents=True)
        md = notes / "a.md"
        md.write_text(
            "---\ntitle: 原始笔记标题\nauthor: 张三\ndate: 2026-01-01\n"
            "url: https://example.com/a\n---\n# 原标题\n\n- 要点 A\n- 要点 B\n",
            encoding="utf-8")
        (notes / "a_copy.md").write_text(md.read_text(encoding="utf-8"), encoding="utf-8")
        txt = notes / "sub" / "b.txt"
        txt.write_text("这是一份纯文本笔记。\n包含两行内容。\n", encoding="utf-8")
        html = notes / "c.html"
        html.write_text(
            "<html><head><title>网页笔记标题</title><style>.x{color:red}</style></head>"
            "<body><h1>网页大标题</h1><p>网页正文内容。</p><ul><li>条目一</li><li>条目二</li></ul>"
            "<script>alert(1)</script></body></html>", encoding="utf-8")
        docx = tmp / "d.docx"
        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>聚合测试标题</w:t></w:r></w:p>'
            '<w:p><w:r><w:t>第一段内容。</w:t></w:r></w:p>'
            '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
            '<w:r><w:t>列表项一</w:t></w:r></w:p>'
            '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>列A</w:t></w:r></w:p></w:tc>'
            '<w:tc><w:p><w:r><w:t>列B</w:t></w:r></w:p></w:tc></w:tr>'
            '<w:tr><w:tc><w:p><w:r><w:t>值1</w:t></w:r></w:p></w:tc>'
            '<w:tc><w:p><w:r><w:t>值2</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
            '</w:body></w:document>')
        core_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/">'
            '<dc:title>Word 文档标题</dc:title><dc:creator>李四</dc:creator>'
            '<dcterms:created>2025-12-31T00:00:00Z</dcterms:created></cp:coreProperties>')
        with zipfile.ZipFile(docx, "w") as zf:
            zf.writestr("word/document.xml", doc_xml)
            zf.writestr("docProps/core.xml", core_xml)
        pdf = tmp / "e.pdf"
        pdf.write_bytes(_make_minimal_pdf("Hello PDF Note 2026"))
        out_dir = tmp / "work"
        proc = run([sys.executable, SCRIPTS / "ingest_notes.py",
                    "--inputs", notes, docx, pdf, "--output-dir", out_dir])
        try:
            payload = parse_json_stdout(proc.stdout)
        except ValueError:
            payload = {}
        by_name = {s.get("name"): s for s in payload.get("sources", [])}
        pdf_backend = ingest_notes.pdf_backend()
        expected_ok = 6 if pdf_backend else 5
        a = by_name.get("a.md", {})
        a_copy = by_name.get("a_copy.md", {})
        b = by_name.get("b.txt", {})
        c = by_name.get("c.html", {})
        d = by_name.get("d.docx", {})
        e = by_name.get("e.pdf", {})
        d_text = Path(d["text_file"]).read_text(encoding="utf-8") if d.get("text_file") else ""
        c_text = Path(c["text_file"]).read_text(encoding="utf-8") if c.get("text_file") else ""
        pdf_ok = (e.get("error") is None and e.get("pages") == 1
                  and "Hello PDF Note 2026" in Path(e.get("text_file") or "").read_text(encoding="utf-8")) if pdf_backend else (
                  bool(e.get("error")) and "PDF" in str(e.get("error")))
        combined = Path(payload.get("combined_file") or "").read_text(encoding="utf-8") if payload.get("combined_file") and Path(payload.get("combined_file")).is_file() else ""
        manifest_ok = False
        if payload.get("manifest_file") and Path(payload["manifest_file"]).is_file():
            manifest_ok = json.loads(Path(payload["manifest_file"]).read_text(encoding="utf-8")).get("ok_count") == expected_ok
        core_ok = (
            proc.returncode == 0 and payload.get("success") is True
            and payload.get("count") == 6 and payload.get("ok_count") == expected_ok
            and payload.get("error_count") == 6 - expected_ok
            and payload.get("formats", {}).get("markdown") == 2
            and payload.get("formats", {}).get("text") == 1
            and payload.get("formats", {}).get("html") == 1
            and payload.get("formats", {}).get("docx") == 1
            and (payload.get("formats", {}).get("pdf") == 1) == bool(pdf_backend)
            and a.get("title") == "原始笔记标题" and a.get("author") == "张三"
            and a.get("published") == "2026-01-01" and a.get("url") == "https://example.com/a"
            and a_copy.get("duplicate_of") == a.get("index")
            and b.get("title") == "b" and b.get("char_count", 0) > 0
            and c.get("title") == "网页笔记标题"
            and "网页正文内容" in c_text and "条目一" in c_text
            and "color:red" not in c_text and "alert(1)" not in c_text
            and d.get("title") == "Word 文档标题" and d.get("author") == "李四"
            and d.get("published") == "2025-12-31"
            and "聚合测试标题" in d_text and "- 列表项一" in d_text
            and "| 列A | 列B |" in d_text and "| 值1 | 值2 |" in d_text
            and pdf_ok
        )
        check("ingest_notes 抽取：md 元信息 / txt / html（去脚本样式）/ docx（标题、列表、表格）/ pdf 文本 / 输入目录递归与重复标记",
              core_ok, "rc={0} count={1} ok={2} formats={3} pdf_backend={4}".format(
                  proc.returncode, payload.get("count"), payload.get("ok_count"), payload.get("formats"), pdf_backend))

        combined_ok = (
            combined.startswith("# 输入来源合并稿")
            and "# [来源 01]" in combined and "# [来源 02]" in combined
            and "要点 A" in combined and "第一段内容" in combined
            and "由 scripts/ingest_notes.py 生成" in combined
            and manifest_ok
        )
        # 失败路径：不支持的格式 + 旧版 .doc（假 OLE 头，非 zip）
        bad_file = tmp / "bad.xyz"
        bad_file.write_text("x", encoding="utf-8")
        doc_file = tmp / "legacy.doc"
        doc_file.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64)
        proc_bad = run([sys.executable, SCRIPTS / "ingest_notes.py",
                        "--inputs", bad_file, doc_file, "--output-dir", tmp / "work_bad"])
        try:
            bad_payload = parse_json_stdout(proc_bad.stdout)
        except ValueError:
            bad_payload = {}
        bad_sources = {s.get("name"): s for s in bad_payload.get("sources", [])}
        bad_ok = (
            proc_bad.returncode == 1 and bad_payload.get("success") is False
            and bad_payload.get("count") == 2 and bad_payload.get("ok_count") == 0
            and "所有来源都提取失败" in str(bad_payload.get("error"))
            and "不支持的文件格式" in str(bad_sources.get("bad.xyz", {}).get("error"))
            and bool(bad_sources.get("legacy.doc", {}).get("error"))
            and "doc" in str(bad_sources.get("legacy.doc", {}).get("error")).lower()
        )
        check("ingest_notes 输出 sources.md 分段与 sources.json 清单；不支持的格式 / 旧版 .doc 给出明确错误并退出 1",
              combined_ok and bad_ok, "combined={0} bad={1}".format(combined_ok, bad_ok))

        # 增量更新：--base 成熟笔记 + 新笔记；底稿 [现有笔记]，新来源编号接续成熟笔记最大编号
        base_note = tmp / "mature.md"
        base_note.write_text(
            "# 机器学习面试题精讲\n\n**来源**：[01] a.md；[02] b.md\n"
            "**覆盖核对**：来源 01：原文 2 个单元，已覆盖 2 个；来源 02：原文 1 个单元，已覆盖 1 个；"
            "合计 3/3；缺项及原因：无\n",
            encoding="utf-8")
        new_note = tmp / "new.md"
        new_note.write_text("# 新增笔记\n\n- 要点 C\n- 要点 D\n", encoding="utf-8")
        inc_dir = tmp / "work_inc"
        proc_inc = run([sys.executable, SCRIPTS / "ingest_notes.py",
                        "--inputs", new_note, "--base", base_note, "--output-dir", inc_dir])
        try:
            inc = parse_json_stdout(proc_inc.stdout)
        except ValueError:
            inc = {}
        inc_combined = Path(inc.get("combined_file") or "").read_text(encoding="utf-8") \
            if inc.get("combined_file") and Path(inc.get("combined_file")).is_file() else ""
        inc_base = inc.get("base") or {}
        inc_source = (inc.get("sources") or [{}])[0]
        inc_ok = (
            proc_inc.returncode == 0 and inc.get("success") is True
            and inc.get("mode") == "incremental"
            and inc_base.get("path") == str(base_note)
            and inc_base.get("title") == "机器学习面试题精讲"
            and inc_base.get("source_offset") == 2
            and inc_base.get("next_source_index") == 3
            and Path(inc_base.get("text_file") or "").is_file()
            and inc_source.get("index") == 3
            and inc.get("count") == 1 and inc.get("ok_count") == 1
            and inc_combined.startswith("# 输入来源合并稿（增量更新：")
            and "# [现有笔记] 机器学习面试题精讲" in inc_combined
            and "# [来源 03]" in inc_combined
            and "要点 C" in inc_combined
            and base_note.read_text(encoding="utf-8").startswith("# 机器学习面试题精讲")
        )
        proc_inc_bad = run([sys.executable, SCRIPTS / "ingest_notes.py",
                            "--inputs", new_note, "--base", tmp / "no_such_base.md",
                            "--output-dir", tmp / "work_inc_bad"])
        try:
            inc_bad = parse_json_stdout(proc_inc_bad.stdout)
        except ValueError:
            inc_bad = {}
        inc_bad_ok = (
            proc_inc_bad.returncode == 1 and inc_bad.get("success") is False
            and inc_bad.get("mode") == "incremental"
            and "成熟笔记" in str(inc_bad.get("error"))
            and "不存在" in str((inc_bad.get("base") or {}).get("error"))
        )
        check("ingest_notes 增量更新（--base）：[现有笔记] 底稿、新来源编号顺延、manifest 字段；缺 base 明确报错",
              inc_ok and inc_bad_ok, "inc={0} bad={1}".format(inc_ok, inc_bad_ok))


def test_transcribe_batch_and_thread_cap():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import transcribe
    finally:
        sys.path.pop(0)

    class _Seg:
        def __init__(self, start, text):
            self.start, self.text = start, text

    class _Info:
        language = "zh"
        language_probability = 0.98

    class _FakeModel:
        def __init__(self):
            self.calls = []

        def transcribe(self, audio, **kwargs):
            self.calls.append(kwargs)
            return iter([_Seg(0.0, "你好"), _Seg(1.5, "世界")]), _Info()

    fake = _FakeModel()
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        audio = Path(tmp) / "a.m4a"
        audio.write_bytes(b"fake")
        pairs, _ = transcribe._faster_run(
            fake, audio, "zh", batch_size=8, beam_size=1, without_timestamps=True)
        pairs_plain, _ = transcribe._faster_run(fake, audio, "zh", batch_size=1)

    batching_ok = (
        pairs == [(0.0, "你好"), (1.5, "世界")]
        and pairs_plain == [(0.0, "你好"), (1.5, "世界")]
        and len(fake.calls) >= 2
        and fake.calls[0].get("beam_size") == 1
        and fake.calls[0].get("without_timestamps") is True
        and fake.calls[-1].get("beam_size") == transcribe.DEFAULT_BEAM_SIZE
        and fake.calls[-1].get("without_timestamps") is False
    )

    cpu_cap, _ = transcribe._job_thread_cap_info(device="cpu")
    orig_cuda = transcribe._cuda_available
    try:
        transcribe._cuda_available = lambda: False
        cap_nocuda, _ = transcribe._job_thread_cap_info(device="auto")
        transcribe._cuda_available = lambda: True
        cap_gpu, _ = transcribe._job_thread_cap_info(device="auto")
    finally:
        transcribe._cuda_available = orig_cuda

    expect_gpu = max(1, min(transcribe.MAX_JOB_THREADS, os.cpu_count() or 1))
    # Windows 下若本机有 pip 安装的 nvidia/*/bin，调用后应被加入 PATH（幂等、不抛错）
    import site as _site
    nv_dirs = []
    for sp in list(_site.getsitepackages()) + [str(Path(sys.prefix) / "Lib" / "site-packages")]:
        nv_dirs += [str(p) for p in sorted((Path(sp) / "nvidia").glob("*/bin")) if p.is_dir()]
    transcribe._ensure_nvidia_dll_paths()
    transcribe._ensure_nvidia_dll_paths()
    path_parts = os.environ.get("PATH", "").split(os.pathsep)
    dll_ok = True if os.name != "nt" else all(d in path_parts for d in nv_dirs)
    cap_ok = (
        transcribe.DEFAULT_BEAM_SIZE == 5
        and cpu_cap == 1 and cap_nocuda == 1 and cap_gpu == expect_gpu
        and transcribe.MAX_JOB_THREADS == 3
        and dll_ok
    )
    check(
        "transcribe 批推理：批路径不可用时回落逐段；beam/无时间戳参数透传；线程上限（GPU≤3，CPU/无 CUDA=1）；nvidia DLL 自动入 PATH",
        batching_ok and cap_ok,
        "pairs={0} beam={1} nots={2} caps=(cpu:{3}, nocuda:{4}, gpu:{5}) nv_dirs={6}".format(
            len(pairs), fake.calls[0].get("beam_size") if fake.calls else None,
            fake.calls[0].get("without_timestamps") if fake.calls else None,
            cpu_cap, cap_nocuda, cap_gpu, len(nv_dirs)),
    )


def test_transcribe_many_offline():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import transcribe
    finally:
        sys.path.pop(0)

    import threading
    lock = threading.Lock()
    state = {"now": 0, "max": 0}

    class _FakeTranscriber:
        loads = 0

        def __init__(self, model_name="turbo", device="auto", batch_size=0, beam_size=5):
            type(self).loads += 1
            self.device = "auto"
            self.batch_size = batch_size
            self.beam_size = beam_size

        def run(self, audio_path, language=None, timestamps=True):
            with lock:
                state["now"] += 1
                state["max"] = max(state["max"], state["now"])
            time.sleep(0.15)
            with lock:
                state["now"] -= 1
            text = "内容:" + Path(audio_path).stem
            return text, [(0.0, text)]

    single_ok = parallel_ok = False
    multi = {}
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        dir_a, dir_b = tmp / "a", tmp / "b"
        dir_a.mkdir()
        dir_b.mkdir()
        (dir_a / "a.m4a").write_bytes(b"x")
        (dir_b / "b.m4a").write_bytes(b"x")
        out_a, out_b = dir_a / "transcript.txt", dir_b / "transcript.txt"

        # 1) 顺序模式：模型只加载一次，按顺序处理多个音频
        orig_tr = transcribe._Transcriber
        transcribe._Transcriber = _FakeTranscriber
        try:
            single = transcribe.transcribe_many(
                [(str(dir_a), str(out_a)), (str(dir_b), str(out_b))],
                model="turbo", timestamps=True, device="cpu", workers=1)
        finally:
            transcribe._Transcriber = orig_tr
        single_ok = (
            single.get("success") is True and single.get("mode") == "local"
            and single.get("workers") == 1 and single.get("max_workers") == 1
            and len(single.get("jobs", [])) == 2
            and single["jobs"][0]["index"] == 1 and single["jobs"][1]["index"] == 2
            and _FakeTranscriber.loads == 1
            and out_a.is_file() and "[00:00:00] 内容:a" in out_a.read_text(encoding="utf-8")
            and out_b.is_file() and "[00:00:00] 内容:b" in out_b.read_text(encoding="utf-8")
        )

        # 2) 并发模式：多线程共享同一个模型（只加载一次），实际并发不超过上限，请求值被限制
        jobs = []
        for i in range(4):
            d = tmp / ("p{0}".format(i))
            d.mkdir()
            (d / "x.m4a").write_bytes(b"x")
            jobs.append((str(d), str(d / "t.txt")))

        _FakeTranscriber.loads = 0
        state["now"] = 0
        state["max"] = 0
        orig_cuda = transcribe._cuda_available
        transcribe._Transcriber = _FakeTranscriber
        transcribe._cuda_available = lambda: True
        try:
            multi = transcribe.transcribe_many(jobs, model="turbo", device="auto",
                                               batch_size=8, workers=9)
        finally:
            transcribe._Transcriber = orig_tr
            transcribe._cuda_available = orig_cuda
        expect_cap = max(1, min(transcribe.MAX_JOB_THREADS, os.cpu_count() or 1))
        parallel_ok = (
            multi.get("success") is True and multi.get("mode") == "parallel"
            and multi.get("workers") == expect_cap and multi.get("max_workers") == expect_cap
            and multi.get("beam_size") == 5
            and [j["index"] for j in multi.get("jobs", [])] == [1, 2, 3, 4]
            and _FakeTranscriber.loads == 1
            and state["max"] == expect_cap
        )

    # 3) 输入校验：缺音频的目录在加载模型前报错；CLI 参数个数不匹配报错
    bad = transcribe.transcribe_many([(str(Path(tmp) / "missing"), str(Path(tmp) / "x.txt"))])
    proc = run([sys.executable, SCRIPTS / "transcribe.py",
                "--input-dir", "a", "--input-dir", "b", "--output", "x"])
    try:
        cli_payload = parse_json_stdout(proc.stdout)
    except ValueError:
        cli_payload = {}
    cli_ok = (
        bad.get("success") is False and "没有音频文件" in str(bad.get("error"))
        and proc.returncode != 0 and cli_payload.get("success") is False
        and "数量不一致" in str(cli_payload.get("error"))
    )
    check(
        "transcribe 批量：共享单模型（只加载一次）；多线程并发受上限限制；CLI 参数校验",
        single_ok and parallel_ok and cli_ok,
        "loads={0} max_concurrent={1} workers={2}/{3}".format(
            _FakeTranscriber.loads, state["max"], multi.get("workers", "?"),
            multi.get("max_workers", "?")),
    )


def test_note_path():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import note_path
    finally:
        sys.path.pop(0)
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        info = tmp / "demo.info.json"
        info.write_text(json.dumps({
            "uploader": "测试博主",
            "title": "为什么你总是拖延？3 个方法 #效率# #自我管理[话题]#",
            "upload_date": "20261229",
        }, ensure_ascii=False), encoding="utf-8")
        res = note_path.resolve_note_path(base_dir=tmp, info_json=info, today="20261230")
        want_dir = tmp / "测试博主"
        want_name = "20261229-为什么你总是拖延-3-个方法.md"
        ok1 = (
            res["date"] == "20261229" and res["date_source"] == "publish"
            and Path(res["path"]) == want_dir / want_name and res["collision"] is False
        )
        want_dir.mkdir()
        (want_dir / want_name).write_text("old", encoding="utf-8")
        res2 = note_path.resolve_note_path(base_dir=tmp, info_json=info, today="20261230")
        ok2 = (
            res2["collision"] is True
            and Path(res2["alternative_path"]).name == "20261229-为什么你总是拖延-3-个方法-2.md"
        )
        res3 = note_path.resolve_note_path(
            base_dir=tmp, info={"uploader": "A/B", "title": ""}, today="20261230")
        ok3 = (
            res3["date"] == "20261230" and res3["date_source"] == "digest"
            and res3["author_dir"] == "A-B" and res3["title_slug"] == "未命名"
            and res3["filename"] == "20261230-未命名.md"
        )
        long_title = "这是一个超过三十个字符的超长标题用来验证自动生成的文件名不会截断标题简述且完整保留全部内容"
        res4 = note_path.resolve_note_path(
            base_dir=tmp, info={"uploader": "测试博主", "title": long_title}, today="20261230")
        ok4 = (
            len(long_title) > 30
            and res4["title_slug"] == long_title
            and res4["filename"] == "20261230-" + long_title + ".md"
        )
        check(
            "note_path：<作者>/<yyyymmdd>-<标题>.md、发布日期优先、日期回退、冲突备选名、超长标题不截断",
            ok1 and ok2 and ok3 and ok4,
            "{0} | {1} | long={2} chars".format(res["filename"], res["date_source"], len(res4["title_slug"])),
        )


def test_xhs_note():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import xhs_note
        import download
    finally:
        sys.path.pop(0)

    note_id = "6411cf99000000001300b6d9"
    state = {
        "note": {
            "noteDetailMap": {
                note_id: {
                    "note": {
                        "noteId": note_id,
                        "type": "normal",
                        "title": "测试笔记标题",
                        "desc": "这是正文第一段。",
                        "user": {"userId": "u001", "nickname": "测试博主"},
                        "time": 1767000000000,
                        "ipLocation": "上海",
                        "imageList": [
                            {"urlDefault": "https://img.example.test/a.jpg",
                             "width": 1080, "height": 1440,
                             "infoList": [{"imageScene": "WB_DFT",
                                           "url": "https://img.example.test/a_dft.jpg"}]},
                            {"urlPre": "https://img.example.test/b.jpg",
                             "width": 1080, "height": 1440},
                        ],
                        "tagList": [{"name": "标签A"}, {"name": "标签B"}],
                        "interactInfo": {"likedCount": "1234", "collectedCount": "234"},
                    }
                }
            }
        }
    }
    html = ("<html><script>window.__INITIAL_STATE__="
            + json.dumps(state, ensure_ascii=False) + "</script></html>")
    parsed = xhs_note.parse_note_html(
        html, "https://www.xiaohongshu.com/explore/" + note_id)

    calls = []

    def fake_get(url, headers=None, timeout=30):
        calls.append(url)
        if "xhslink.com" in url:
            return (html.encode("utf-8"), "text/html; charset=utf-8",
                    "https://www.xiaohongshu.com/discovery/item/" + note_id + "?xsec_token=x")
        if "img.example.test" in url:
            return b"\xff\xd8\xff\xe0FAKEJPEG", "image/jpeg", url
        raise AssertionError("unexpected url: " + url)

    original_get = xhs_note._http_get
    original_probe = xhs_note.probe_note
    xhs_note._http_get = fake_get
    try:
        with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
            tmp = Path(tmp)
            payload = xhs_note.fetch_note("http://xhslink.com/a/AbCd1234", tmp, timeout=5)
            info_path = tmp / (note_id + ".info.json")
            info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {}
            image_files = [Path(p) for p in payload.get("image_files", [])]
            ok = (
                payload.get("success") is True
                and payload.get("note_id") == note_id
                and payload.get("author") == "测试博主"
                and payload.get("upload_date") == "20251229"
                and payload.get("image_count") == 2
                and len(image_files) == 2 and all(p.is_file() and p.stat().st_size > 0 for p in image_files)
                and info.get("uploader") == "测试博主" and info.get("platform") == "xiaohongshu"
                and "https://img.example.test/a_dft.jpg" in calls
                and "https://img.example.test/a.jpg" not in calls
            )
            check(
                "xhs_note 离线端到端：短链解析 + 正文/元信息 + 图片下载 + 优先 WB_DFT 图源",
                ok and parsed.get("title") == "测试笔记标题"
                and parsed.get("tags") == ["标签A", "标签B"]
                and parsed.get("note_type") == "image",
                "author={0} date={1} images={2}".format(
                    payload.get("author"), payload.get("upload_date"), len(image_files)),
            )

            # 图文笔记请求 audio/video → 明确报错而不是让 yt-dlp 空跑
            xhs_note.probe_note = lambda url, **kw: {"has_video": False, "note_type": "image"}
            res_audio = download.download(
                "https://www.xiaohongshu.com/explore/" + note_id, tmp / "audio_try", mode="audio")
            res_note_on_bili = download.download(
                "https://www.bilibili.com/video/BV1xx411c7BF", tmp / "bili_try", mode="note")
            res_youtube = download.download(
                "https://www.youtube.com/watch?v=dQw4w9WgXcQ", tmp / "yt_try", mode="subs")
            check(
                "图文笔记拒绝 audio/video；note 模式拒绝 B站；YouTube 等未支持链接被拒绝",
                res_audio.get("success") is False and "图文笔记" in str(res_audio.get("error"))
                and res_note_on_bili.get("success") is False
                and "仅支持图文链接" in str(res_note_on_bili.get("error"))
                and res_youtube.get("success") is False
                and "不支持的链接" in str(res_youtube.get("error"))
                and "仅支持 B站" in str(res_youtube.get("error")),
                str(res_audio.get("error"))[:60],
            )

            # 未登录/无效链接被重定向 → 明确的错误原因与可操作提示
            login_err = None
            try:
                xhs_note.parse_note_html(
                    "<html></html>",
                    "https://www.xiaohongshu.com/login?redirectPath=%2Fexplore%2F" + note_id)
            except xhs_note.NoteFetchError as exc:
                login_err = exc
            login_msg = str(login_err) if login_err else ""
            login_hint = getattr(login_err, "hint", "") or ""
            dead_err = None
            try:
                xhs_note.parse_note_html(
                    html, "https://www.xiaohongshu.com/404?error_code=300031&error_msg=x")
            except xhs_note.NoteFetchError as exc:
                dead_err = exc
            dead_msg = str(dead_err) if dead_err else ""
            dead_hint = getattr(dead_err, "hint", "") or ""
            check(
                "xhs_note 重定向识别：登录页 / 404 给出明确原因与获取指引",
                ("登录" in login_msg and "--cookies" in login_hint)
                and ("无法浏览" in dead_msg and "xsec_token" in dead_msg and "分享" in dead_hint),
                (dead_msg or login_msg or "no-error")[:48],
            )
    finally:
        xhs_note._http_get = original_get
        xhs_note.probe_note = original_probe


def test_bili_note():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import bili_note
        import download
    finally:
        sys.path.pop(0)

    opus_id = "1288262718747312150"
    state = {
        "detail": {
            "id_str": opus_id, "type": 1,
            "basic": {"article_type": 0, "rid_str": opus_id},
            "modules": [
                {"module_type": "MODULE_TYPE_TITLE", "module_title": {"text": "测试图文标题"}},
                {"module_type": "MODULE_TYPE_AUTHOR", "module_author": {
                    "name": "测试UP", "mid": 12345, "pub_ts": 1798785438,
                    "pub_time": "2027年01月01日 14:37"}},
                {"module_type": "MODULE_TYPE_TOPIC", "module_topic": {"name": "测试话题"}},
                {"module_type": "MODULE_TYPE_TOP", "module_top": {"display": {"album": {
                    "pics": [{"url": "http://i0.hdslb.com/cover.jpg", "width": 816, "height": 459}]}}}},
                {"module_type": "MODULE_TYPE_CONTENT", "module_content": {"paragraphs": [
                    {"para_type": 1, "text": {"nodes": [
                        {"type": "TEXT_NODE_TYPE_WORD", "word": {"words": "第一段正文。"}},
                        {"type": "TEXT_NODE_TYPE_RICH", "rich": {"text": "[表情]"}}]}},
                    {"para_type": 2, "pic": {"pics": [
                        {"url": "http://i0.hdslb.com/new_dyn/pic1.jpg", "width": 1080, "height": 1440},
                        {"url": "https://i0.hdslb.com/new_dyn/pic2.png", "width": 800, "height": 600}]}},
                    {"para_type": 1, "text": {"nodes": [
                        {"type": "TEXT_NODE_TYPE_WORD", "word": {"words": "第二段正文。"}}]}},
                ]}},
                {"module_type": "MODULE_TYPE_STAT", "module_stat": {
                    "like": {"count": 12}, "comment": {"count": 3},
                    "favorite": {"count": 4}, "forward": {"count": 5}}},
                {"module_type": "MODULE_TYPE_COPYRIGHT", "module_copyright": {"right_text": ""}},
            ],
        }
    }
    opus_url = "https://www.bilibili.com/opus/" + opus_id
    html = ("<html><script>window.__INITIAL_STATE__=" + json.dumps(state, ensure_ascii=False)
            + "</script></html>")
    api_data = {
        "id": 54575345, "title": "接口专栏标题",
        "author": {"name": "接口作者", "mid": 99},
        "publish_time": 1798732740,
        "stats": {"like": 1, "reply": 2, "share": 3, "favorite": 4, "coin": 5, "view": 6},
        "image_urls": ["http://i0.hdslb.com/cover2.jpg"],
        "opus": {"opus_id": 1288036399739568160, "title": "接口专栏标题", "content": {
            "paragraphs": [
                {"para_type": 1, "text": {"nodes": [{"word": {"words": "接口正文。"}}]}},
                {"para_type": 2, "pic": {"pics": [{"url": "http://i0.hdslb.com/new_dyn/p.jpg",
                                                  "width": 10, "height": 20}]}}]}},
    }
    calls = []

    def fake_get(url, headers=None, timeout=30):
        calls.append(url)
        if "api.bilibili.com/x/article/view" in url:
            return (json.dumps({"code": 0, "data": api_data}, ensure_ascii=False).encode("utf-8"),
                    "application/json", url)
        if "www.bilibili.com/read/cv" in url:
            return b"<html><body>legacy shell without state</body></html>", "text/html; charset=utf-8", url + "/"
        if "www.bilibili.com/opus/" in url:
            return html.encode("utf-8"), "text/html; charset=utf-8", url
        if "i0.hdslb.com/cover.jpg" in url:
            return b"IMGCOVER", "image/jpeg", url
        if "i0.hdslb.com/new_dyn/pic1.jpg" in url:
            return b"IMG1", "image/jpeg", url
        if "i0.hdslb.com/new_dyn/pic2.png" in url:
            return b"IMG2", "image/png", url
        if "i0.hdslb.com/cover2.jpg" in url:
            return b"IMGCOVER2", "image/jpeg", url
        if "i0.hdslb.com/new_dyn/p.jpg" in url:
            return b"IMGP", "image/jpeg", url
        raise AssertionError("unexpected url: " + url)

    original_get = bili_note._http_get
    bili_note._http_get = fake_get
    try:
        with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
            tmp = Path(tmp)
            payload = bili_note.fetch_note(opus_url, tmp / "opus")
            info_path = Path(payload.get("info_json") or "")
            info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.is_file() else {}
            images = [Path(p) for p in payload.get("image_files", [])]
            ok_opus = (
                payload.get("success") is True
                and payload.get("note_id") == "opus" + opus_id
                and payload.get("content_type") == "opus"
                and payload.get("title") == "测试图文标题"
                and payload.get("author") == "测试UP"
                and payload.get("upload_date") == "20270101"
                and payload.get("image_count") == 3
                and len(images) == 3 and all(p.is_file() and p.stat().st_size > 0 for p in images)
                and info.get("description") == "第一段正文。[表情]\n\n第二段正文。"
                and info.get("platform") == "bilibili" and info.get("extractor") == "bili_note"
                and info.get("webpage_url") == opus_url
                and info.get("interact") == {"like": 12, "comment": 3, "favorite": 4, "share": 5}
                and info.get("tags") == ["测试话题"]
                and all(i["url"].startswith("https://") for i in info.get("images", []))
            )
            check(
                "bili_note 离线端到端：图文动态 opus 解析（作者 / 标题 / 话题 / 正文节点 / 组图 / 互动）+ 图片下载 + info.json",
                ok_opus,
                "id={0} imgs={1} chars={2}".format(payload.get("note_id"), len(images), payload.get("char_count")),
            )

            # 专栏：页面壳无 state 时回退 x/article/view 接口
            article_payload = bili_note.fetch_note(
                "https://www.bilibili.com/read/cv54575345", tmp / "article")
            api_info_path = Path(article_payload.get("info_json") or "")
            api_info = json.loads(api_info_path.read_text(encoding="utf-8")) if api_info_path.is_file() else {}
            api_images = [Path(p) for p in article_payload.get("image_files", [])]
            ok_api = (
                article_payload.get("success") is True
                and article_payload.get("note_id") == "cv54575345"
                and article_payload.get("content_type") == "article"
                and article_payload.get("title") == "接口专栏标题"
                and article_payload.get("author") == "接口作者"
                and article_payload.get("upload_date") == "20261231"
                and article_payload.get("image_count") == 2
                and len(api_images) == 2
                and api_info.get("description") == "接口正文。"
                and api_info.get("webpage_url") == "https://www.bilibili.com/opus/1288036399739568160"
                and any("x/article/view" in c for c in calls)
                and any("已改用专栏接口" in w for w in article_payload.get("warnings", []))
            )
            check(
                "bili_note 离线：专栏页面无 __INITIAL_STATE__ 时回退 x/article/view 接口（正文 / 图片 / 统计）",
                ok_api,
                "id={0} imgs={1}".format(article_payload.get("note_id"), len(api_images)),
            )

            # 专栏页带 state（article_type=4 + 版权 cv 号）→ 归到 cv 笔记
            cv_state = json.loads(json.dumps(state))
            cv_state["detail"]["basic"] = {"article_type": 4, "rid_str": "54575345"}
            for mod in cv_state["detail"]["modules"]:
                if mod.get("module_type") == "MODULE_TYPE_COPYRIGHT":
                    mod["module_copyright"] = {"right_text": "cv54575345"}
            cv_html = ("<html><script>window.__INITIAL_STATE__="
                       + json.dumps(cv_state, ensure_ascii=False) + "</script></html>")

            def fake_get_cv(url, headers=None, timeout=30):
                if "www.bilibili.com/opus/" in url:
                    return cv_html.encode("utf-8"), "text/html; charset=utf-8", url
                return fake_get(url, headers, timeout)

            bili_note._http_get = fake_get_cv
            cv_payload = bili_note.fetch_note("https://www.bilibili.com/opus/1288036399739568160",
                                              tmp / "cv_state", download_images=False)
            check(
                "bili_note 离线：opus 页面识别原专栏编号（basic.article_type=4 / 版权 cv 号 → cv 笔记 ID）",
                cv_payload.get("success") is True and cv_payload.get("note_id") == "cv54575345"
                and cv_payload.get("content_type") == "article",
                str(cv_payload.get("note_id")),
            )
            bili_note._http_get = fake_get

            # 风控 / 接口报错
            risk_data = {"code": -352, "message": "风控校验失败"}
            bili_note._http_get = lambda url, headers=None, timeout=30: (
                json.dumps(risk_data).encode("utf-8"), "application/json", url)
            risk_err = None
            try:
                bili_note._fetch_article_api("54575345", "", 10)
            except bili_note.NoteFetchError as exc:
                risk_err = exc
            finally:
                bili_note._http_get = fake_get
            check(
                "bili_note 离线：专栏接口 -352 给出风控说明与 cookies 指引",
                risk_err is not None and "风控" in str(risk_err) and "--cookies" in (risk_err.hint or ""),
                str(risk_err or "no-error")[:48],
            )

            # download 分发：默认 / note 走 bili_note；audio/video 明确报错；note 模式拒绝 B站视频
            captured = {}

            def fake_fetch(url, output_dir, **kw):
                captured["url"] = url
                return {"success": True, "platform": "bilibili", "mode": "note", "note_id": "opus1"}

            original_fetch = bili_note.fetch_note
            original_resolve = download.resolve_short_url
            bili_note.fetch_note = fake_fetch
            try:
                r_note = download.download(opus_url, tmp / "d1", mode="subs")
                r_audio = download.download(opus_url, tmp / "d2", mode="audio")
                r_video_reject = download.download("https://www.bilibili.com/video/BV1xx411c7BF",
                                                   tmp / "d3", mode="note")
                download.resolve_short_url = lambda url, timeout=15: opus_url
                r_b23 = download.download("https://b23.tv/abcdef", tmp / "d4", mode="subs")
            finally:
                bili_note.fetch_note = original_fetch
                download.resolve_short_url = original_resolve
            check(
                "download 分发：B站图文默认模式走 bili_note、b23 短链解析为图文；audio/video 与视频 note 模式给出明确错误",
                r_note.get("success") is True and captured.get("url") == opus_url
                and r_b23.get("success") is True
                and r_audio.get("success") is False and "B站图文没有音频/视频" in str(r_audio.get("error"))
                and r_video_reject.get("success") is False and "仅支持图文链接" in str(r_video_reject.get("error")),
                "note={0} audio_err={1}".format(r_note.get("success"), str(r_audio.get("error"))[:24]),
            )
    finally:
        bili_note._http_get = original_get


def test_xueqiu_note():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import xueqiu_note
        import download
    finally:
        sys.path.pop(0)

    status = {
        "id": 423107570, "user_id": 7442138062, "title": "", "created_at": 1798796647000,
        "is_column": False, "truncated": False,
        "text": ('<p>第一段<br/>第二行</p><p>第二段 <a href="https://xueqiu.com/S/SH600519" '
                 'target="_blank">$贵州茅台(SH600519)$</a>&nbsp;结束</p><ul><li>要点一</li></ul>'),
        "description": "第一段<br/>第二行（截断）",
        "pic": "https://xqimg.imedao.com/a.jpg!thumb.jpg,https://xqimg.imedao.com/b.png!thumb.jpg",
        "pic_sizes": [{"width": 1200, "height": 800}, {"width": 640, "height": 480}],
        "image_info_list": [{"filename": "a.jpg", "width": 1200, "height": 800},
                            {"filename": "b.png", "width": 640, "height": 480}],
        "tags": ["价值投资", {"name": "白酒"}], "topic_title": "测试话题",
        "like_count": 9, "reply_count": 10, "retweet_count": 2, "fav_count": 3, "view_count": 100,
        "user": {"screen_name": "赛蒙投资", "id": 7442138062},
    }
    html = ("<html><script>window.SNOWMAN_STATUS = "
            + json.dumps(status, ensure_ascii=False) + ";</script></html>")
    calls = []

    def fake_get(url, headers=None, timeout=30):
        calls.append(url)
        if "xueqiu.com/7442138062/423107570" in url:
            return (html.encode("utf-8"), "text/html; charset=utf-8",
                    "https://www.xueqiu.com/7442138062/423107570")
        if "xqimg.imedao.com/a.jpg" in url:
            return b"IMGA", "image/jpeg", url
        if "xqimg.imedao.com/b.png" in url:
            return b"IMGB", "image/png", url
        if "xueqiu.com/7442138062/423999" in url:
            return b"<html><body>no status here</body></html>", "text/html; charset=utf-8", url
        raise AssertionError("unexpected url: " + url)

    original_get = xueqiu_note._http_get
    xueqiu_note._http_get = fake_get
    try:
        with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
            tmp = Path(tmp)
            url = "https://xueqiu.com/7442138062/423107570?from=timeline"
            payload = xueqiu_note.fetch_note(url, tmp / "xq")
            info_path = Path(payload.get("info_json") or "")
            info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.is_file() else {}
            img_files = [Path(p) for p in payload.get("image_files", [])]
            text = info.get("description", "")
            ok = (
                payload.get("success") is True
                and payload.get("note_id") == "xq423107570"
                and payload.get("title") == "第一段"
                and payload.get("author") == "赛蒙投资"
                and payload.get("upload_date") == "20270101"
                and payload.get("image_count") == 2
                and len(img_files) == 2 and all(p.is_file() and p.stat().st_size > 0 for p in img_files)
                and "第一段\n第二行" in text and "第二段 $贵州茅台(SH600519)$ 结束" in text
                and "- 要点一" in text and "<br" not in text and "&nbsp;" not in text
                and [i["url"] for i in info.get("images", [])] == [
                    "https://xqimg.imedao.com/a.jpg", "https://xqimg.imedao.com/b.png"]
                and [i["width"] for i in info.get("images", [])] == [1200, 640]
                and info.get("tags") == ["价值投资", "白酒", "测试话题"]
                and info.get("interact") == {"like": 9, "comment": 10, "share": 2, "favorite": 3, "view": 100}
                and info.get("webpage_url") == "https://xueqiu.com/7442138062/423107570"
                and info.get("original_url") == url
                and info.get("platform") == "xueqiu" and info.get("extractor") == "xueqiu_note"
                and info.get("note_type") == "image" and info.get("content_type") == "status"
            )
            check(
                "xueqiu_note 离线端到端：SNOWMAN_STATUS 解析（HTML 正文转纯文本 / 图片去缩略后缀 / 标签 / 互动）+ 图片下载 + info.json",
                ok,
                "id={0} chars={1} imgs={2}".format(payload.get("note_id"), payload.get("char_count"), len(img_files)),
            )

            # 带标题的长文 + 无图 → note_type text
            status2 = json.loads(json.dumps(status))
            status2.update({"id": 423107571, "title": "年度总结 <b>标题</b>", "pic": "", "pic_sizes": [],
                            "image_info_list": [], "is_column": True})
            html2 = ("<html><script>window.SNOWMAN_STATUS = "
                     + json.dumps(status2, ensure_ascii=False) + ";</script></html>")
            xueqiu_note._http_get = lambda u, headers=None, timeout=30: (
                (html2.encode("utf-8"), "text/html; charset=utf-8", u) if "423107571" in u
                else fake_get(u, headers, timeout))
            try:
                p2 = xueqiu_note.fetch_note("https://xueqiu.com/7442138062/423107571", tmp / "xq2")
            finally:
                xueqiu_note._http_get = fake_get
            ok2 = (p2.get("success") is True and p2.get("title") == "年度总结 标题"
                   and p2.get("note_type") == "text" and p2.get("image_count") == 0
                   and p2.get("content_type") == "article")
            check("xueqiu_note 离线：带标题长文（无图）→ text 类型、标题去标签、长文 article", ok2,
                  "{0}/{1}".format(p2.get("note_type"), p2.get("title")))

            # 无 SNOWMAN_STATUS → 明确错误
            bad = xueqiu_note.fetch_note("https://xueqiu.com/7442138062/423999", tmp / "bad")
            check("xueqiu_note 离线：页面缺少 SNOWMAN_STATUS 时返回明确错误与提示",
                  bad.get("success") is False and "未找到帖子内容" in str(bad.get("error"))
                  and "cookies" in str(bad.get("hint")),
                  str(bad.get("error"))[:40])

            # download 分发
            captured = {}

            def fake_fetch(u, output_dir, **kw):
                captured["url"] = u
                return {"success": True, "platform": "xueqiu", "mode": "note", "note_id": "xq1"}

            original_fetch = xueqiu_note.fetch_note
            xueqiu_note.fetch_note = fake_fetch
            try:
                r_ok = download.download(url, tmp / "d1", mode="subs")
                r_audio = download.download(url, tmp / "d2", mode="audio")
                r_badlink = download.download("https://xueqiu.com/S/SH600519", tmp / "d3", mode="subs")
            finally:
                xueqiu_note.fetch_note = original_fetch
            check("download 分发：雪球图文默认模式走 xueqiu_note；audio/video 与非帖子链接给出明确错误",
                  r_ok.get("success") is True and captured.get("url") == url
                  and r_audio.get("success") is False and "雪球图文没有音频/视频" in str(r_audio.get("error"))
                  and r_badlink.get("success") is False and "不是雪球图文帖链接" in str(r_badlink.get("error")),
                  "ok={0} bad={1}".format(r_ok.get("success"), str(r_badlink.get("error"))[:24]))
    finally:
        xueqiu_note._http_get = original_get


def test_xhs_video():
    sys.path.insert(0, str(SCRIPTS))
    try:
        import xhs_note
        import download
    finally:
        sys.path.pop(0)

    note_id = "674051740000000007027a15"
    state = {"note": {"noteDetailMap": {note_id: {"note": {
        "noteId": note_id, "type": "video", "title": "测试视频笔记", "desc": "视频正文说明",
        "user": {"userId": "u9", "nickname": "视频博主"},
        "time": 1767000000000, "ipLocation": "北京",
        "imageList": [{"urlDefault": "https://img.example.test/cover.jpg", "width": 1080, "height": 1920}],
        "tagList": [{"name": "教程"}],
        "video": {
            "capa": {"duration": 95},
            "consumer": {"originVideoKey": "pre_post/origin.mp4"},
            "media": {"stream": {
                "h264": [
                    {"masterUrl": "https://sns-video-bd.xhscdn.com/720.mp4",
                     "backupUrls": ["https://sns-video-bd.xhscdn.com/720b.mp4"],
                     "width": 720, "height": 1280, "fps": 30, "videoBitrate": 1200,
                     "audioBitrate": 128, "size": 3000000, "duration": 95000,
                     "videoCodec": "h264", "audioCodec": "mp4a", "qualityType": "HD"},
                    {"masterUrl": "https://sns-video-bd.xhscdn.com/1080.mp4",
                     "width": 1080, "height": 1920, "fps": 30, "videoBitrate": 2500,
                     "audioBitrate": 128, "size": 6000000, "duration": 95000,
                     "videoCodec": "h264", "audioCodec": "mp4a", "qualityType": "FHD"},
                ],
                "h265": [
                    {"masterUrl": "https://sns-video-bd.xhscdn.com/1080h265.mp4",
                     "width": 1080, "height": 1920, "fps": 30, "videoBitrate": 2000,
                     "size": 5000000, "duration": 95000, "videoCodec": "h265", "qualityType": "FHD"},
                ],
            }},
        },
    }}}}}
    url = "https://www.xiaohongshu.com/explore/" + note_id
    html = ("<html><script>window.__INITIAL_STATE__=" + json.dumps(state, ensure_ascii=False)
            + "</script></html>")
    parsed = xhs_note.parse_note_html(html, url)
    formats = parsed.get("video_formats") or []
    ok_parse = (
        parsed.get("has_video") is True and parsed.get("note_type") == "video"
        and parsed.get("duration") == 95.0 and len(formats) == 3
        and parsed.get("video_origin_url") == "https://sns-video-bd.xhscdn.com/pre_post/origin.mp4"
        and formats[0].get("urls") == ["https://sns-video-bd.xhscdn.com/720.mp4",
                                       "https://sns-video-bd.xhscdn.com/720b.mp4"]
        and formats[0].get("codec") == "h264"
    )

    def fake_get(url_arg, headers=None, timeout=30):
        if "xiaohongshu.com/explore/" in url_arg:
            return html.encode("utf-8"), "text/html; charset=utf-8", url_arg
        if "img.example.test/cover.jpg" in url_arg:
            return b"COVER", "image/jpeg", url_arg
        raise AssertionError("unexpected url: " + url_arg)

    stream_calls = []

    def fake_stream(urls, destination, cookie_header="", timeout=180):
        stream_calls.append(list(urls))
        Path(destination).write_bytes(b"FAKEMP4DATA")
        return {"url": urls[0], "bytes": len(b"FAKEMP4DATA")}

    audio_calls = []

    def fake_extract(source, destination, timeout=600):
        audio_calls.append(str(source))
        Path(destination).write_bytes(b"FAKEM4A")
        return Path(destination)

    original_get = xhs_note._http_get
    original_stream = xhs_note._download_stream
    original_extract = xhs_note._extract_audio
    xhs_note._http_get = fake_get
    xhs_note._download_stream = fake_stream
    xhs_note._extract_audio = fake_extract
    try:
        with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
            tmp = Path(tmp)
            payload = xhs_note.fetch_note(url, tmp / "note")
            info_path = tmp / "note" / (note_id + ".info.json")
            info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.is_file() else {}
            check(
                "xhs_note 视频笔记离线：fetch_note 标记 has_video / note_type=video / duration 并保存封面与 info.json",
                payload.get("success") is True and payload.get("has_video") is True
                and payload.get("note_type") == "video" and payload.get("duration") == 95.0
                and payload.get("image_count") == 1
                and info.get("has_video") is True and info.get("duration") == 95.0
                and info.get("note_type") == "video",
                "dur={0} type={1}".format(payload.get("duration"), payload.get("note_type")),
            )
            check("xhs_note 解析视频流：masterUrl / backupUrls / 短边分辨率 / 时长 / originVideoKey",
                  ok_parse, "formats={0} dur={1}".format(len(formats), parsed.get("duration")))

            # video 模式：默认 720（按短边 720<=720，不选 1080x1920）
            stream_calls.clear()
            p_video = xhs_note.fetch_media(url, tmp / "video", mode="video", max_height=720, note=parsed)
            video_files = [Path(p) for p in p_video.get("video_files", [])]
            ok_video = (
                p_video.get("success") is True and len(video_files) == 1
                and video_files[0].suffix == ".mp4" and video_files[0].read_bytes() == b"FAKEMP4DATA"
                and stream_calls and stream_calls[0][0] == "https://sns-video-bd.xhscdn.com/720.mp4"
                and p_video.get("format", {}).get("height") == 1280
                and p_video.get("duration") == 95.0
            )
            check("xhs_note 视频下载：video 模式按短边选 720p 流（不选 1080p），写出 mp4", ok_video,
                  "fmt={0}".format(p_video.get("format")))

            # audio 模式：下载最小流 → ffmpeg 抽 m4a，临时文件删除
            stream_calls.clear()
            audio_calls.clear()
            p_audio = xhs_note.fetch_media(url, tmp / "audio", mode="audio", max_height=720, note=parsed)
            audio_files = [Path(p) for p in p_audio.get("audio_files", [])]
            ok_audio = (
                p_audio.get("success") is True and len(audio_files) == 1
                and audio_files[0].suffix == ".m4a" and audio_files[0].read_bytes() == b"FAKEM4A"
                and audio_calls and not list((tmp / "audio").glob(".tmp_*"))
                and stream_calls and stream_calls[0][0] == "https://sns-video-bd.xhscdn.com/720.mp4"
            )
            check("xhs_note 视频下载：audio 模式下载流 + ffmpeg 抽 m4a，清理临时文件", ok_audio,
                  "audio_files={0}".format([p.name for p in audio_files]))

            # audio 模式：ffmpeg 不可用 / 抽音频失败 → 保留媒体流为 .m4a 并给出警告
            def failing_extract(source, destination, timeout=600):
                raise RuntimeError("未找到 ffmpeg")

            xhs_note._extract_audio = failing_extract
            p_audio2 = xhs_note.fetch_media(url, tmp / "audio2", mode="audio", note=parsed)
            audio_files2 = [Path(p) for p in p_audio2.get("audio_files", [])]
            check("xhs_note 视频下载：无 ffmpeg 时降级保存完整媒体流为 .m4a 并给出 warning",
                  p_audio2.get("success") is True and len(audio_files2) == 1
                  and audio_files2[0].suffix == ".m4a" and audio_files2[0].read_bytes() == b"FAKEMP4DATA"
                  and any("ffmpeg" in str(w) for w in p_audio2.get("warnings", [])),
                  str(p_audio2.get("warnings"))[:60])
            xhs_note._extract_audio = fake_extract

            # 图文笔记请求 audio/video → 明确报错
            p_img = xhs_note.fetch_media(url, tmp / "img", mode="audio",
                                         note={"has_video": False, "note_type": "image"})
            check("xhs_note：图文笔记请求 audio/video 返回明确错误",
                  p_img.get("success") is False and "图文笔记没有音频/视频" in str(p_img.get("error")),
                  str(p_img.get("error"))[:40])

            # download 分发：视频笔记 audio/video 走 fetch_media（不再交给 yt-dlp）
            dispatched = []
            original_probe = xhs_note.probe_note
            original_fetch_media = xhs_note.fetch_media
            xhs_note.probe_note = lambda u, **kw: parsed

            def fake_fetch_media(u, output_dir, **kw):
                dispatched.append(kw)
                return {"success": True, "platform": "xiaohongshu", "mode": kw.get("mode"),
                        "video_files": ["x.mp4"]}

            xhs_note.fetch_media = fake_fetch_media
            try:
                r_video = download.download(url, tmp / "dl_video", mode="video",
                                            max_height=480, cookie="a1=1")
                r_audio = download.download(url, tmp / "dl_audio", mode="audio", max_height=720)
            finally:
                xhs_note.probe_note = original_probe
                xhs_note.fetch_media = original_fetch_media
            check("download 分发：小红书视频笔记 --video/--audio 走 xhs_note.fetch_media（透传 max-height / cookie）",
                  r_video.get("success") is True and r_audio.get("success") is True
                  and len(dispatched) == 2
                  and dispatched[0].get("mode") == "video" and dispatched[0].get("max_height") == 480
                  and dispatched[0].get("cookie") == "a1=1"
                  and dispatched[1].get("mode") == "audio" and dispatched[1].get("max_height") == 720,
                  str([(d.get("mode"), d.get("max_height")) for d in dispatched]))
    finally:
        xhs_note._http_get = original_get
        xhs_note._download_stream = original_stream
        xhs_note._extract_audio = original_extract


def test_extract_frames():
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        skip("extract_frames 双轨抽帧端到端", "未找到 ffmpeg/ffprobe")
        return
    with tempfile.TemporaryDirectory(prefix="content-digest_smoke_") as tmp:
        tmp = Path(tmp)
        video = tmp / "sample.mp4"
        make = run([
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "color=c=red:s=160x120:d=2:r=5",
            "-f", "lavfi", "-i", "color=c=blue:s=160x120:d=2:r=5",
            "-f", "lavfi", "-i", "color=c=green:s=160x120:d=2:r=5",
            "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
            "-map", "[v]", "-pix_fmt", "yuv420p", str(video),
        ])
        if make.returncode != 0 or not video.exists():
            check("extract_frames 双轨抽帧端到端", False, (make.stderr or "")[:200])
            return
        frames_dir = tmp / "frames"
        proc = run([sys.executable, SCRIPTS / "extract_frames.py",
                    "--input", video, "--output-dir", frames_dir, "--max-frames", "6"])
        try:
            payload = parse_json_stdout(proc.stdout)
        except ValueError as exc:
            check("extract_frames 双轨抽帧端到端", False, str(exc))
            return
        manifest = frames_dir / "frames.json"
        frames = payload.get("frames") or []
        ok = (
            proc.returncode == 0 and payload.get("success") is True
            and manifest.is_file() and 1 <= len(frames) <= 6
            and all(Path(f["file"]).is_file() for f in frames)
            and all(f.get("trigger") in ("anchor", "scene") for f in frames)
            and isinstance(payload.get("coverage"), dict)
            and "max_gap_seconds" in payload["coverage"]
        )
        check(
            "extract_frames 双轨抽帧端到端（frames.json + 实际时间戳）",
            ok,
            "frames={0} coverage={1}".format(payload.get("frame_count"), payload.get("coverage")),
        )


def main():
    print("content-digest 冒烟测试 @ " + str(ROOT))
    print("=" * 60)
    for test in (test_structure, test_scripts_compile, test_utils, test_extract_subtitles,
                 test_setup_check, test_whisper_config, test_config_init, test_cli_help,
                 test_local_transcribe_only,
                 test_no_online_transcribe_api, test_no_youtube_residue, test_note_template,
                 test_xhs_note, test_xhs_video, test_bili_note, test_xueqiu_note,
                 test_work_notes, test_download_commands_and_cookies, test_expand_links,
                 test_batch_prepare, test_login_check, test_ingest_notes,
                 test_transcribe_batch_and_thread_cap, test_transcribe_many_offline,
                 test_note_path, test_extract_frames):
        try:
            test()
        except Exception as exc:  # noqa: BLE001 - 单个用例异常不应中断整体测试
            check(test.__name__ + " 未抛异常", False, "{0}: {1}".format(type(exc).__name__, exc))
    passed = sum(1 for _, ok in _results if ok)
    failed = len(_results) - passed
    print("=" * 60)
    print("结果: {0} 通过 / {1} 失败（共 {2} 项）".format(passed, failed, len(_results)))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
