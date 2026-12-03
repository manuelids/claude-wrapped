#!/usr/bin/env python3
"""Claude Wrapped: a year-in-review of your Claude Code usage.

Reads the local Claude Code transcripts (~/.claude/projects/**/*.jsonl) and, optionally,
git history, and writes a JSON summary plus (with --html) a self-contained Wrapped page
that also has a 9:16 story mode (open it with #story).

Nothing leaves your machine: no network calls except an optional `gh` PR count (--prs).
The summary holds counts only - no prompts, file contents, project names or ticket titles.

Usage:
  python wrapped_stats.py [--year 2026] [--repo PATH ...] [--author PATTERN]
                          [--lang es|en] [--name "Your name"] [--prs]
                          [--categories "Code,Research,DevOps,Bug Fixing,Testing,Architecture"]
                          [--out wrapped.json] [--html wrapped.html] [--video wrapped.mp4]
  python wrapped_stats.py --data wrapped.json --video wrapped.mp4   # re-render a saved summary

--video films the story mode (1080x1920, 30 fps) with Playwright and encodes it with ffmpeg:
  pip install playwright && python -m playwright install chromium
  ffmpeg on PATH, or: pip install imageio-ffmpeg
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "templates", "wrapped.html")

DEFAULT_CATEGORIES = "Code,Research,DevOps,Bug Fixing,Testing,Architecture"


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--year", type=int, default=dt.date.today().year)
    p.add_argument("--projects", default=os.path.expanduser("~/.claude/projects"),
                   help="Claude Code transcripts folder (default ~/.claude/projects)")
    p.add_argument("--repo", action="append", default=[], help="git repo to count commits in (repeatable)")
    p.add_argument("--branch", default="", help="branch/ref to read in each repo (default: current HEAD; --branch=--all reads every branch)")
    p.add_argument("--author", default="", help="git author pattern (default: git config user.email)")
    p.add_argument("--prs", action="store_true", help="count your PRs with the gh CLI (one search call per repo)")
    p.add_argument("--lang", default="es", choices=["es", "en"])
    p.add_argument("--name", default="", help="optional name shown on the hero card")
    p.add_argument("--categories", default=DEFAULT_CATEGORIES, help="comma-separated work categories for the genres card")
    p.add_argument("--out", default="", help="write the JSON summary here (default: print it)")
    p.add_argument("--html", default="", help="also render the Wrapped page to this path")
    p.add_argument("--video", default="", help="also film the 9:16 story as a video (.mp4 or .webm); needs Playwright + ffmpeg")
    p.add_argument("--fps", type=int, default=30, help="video frame rate (default 30)")
    p.add_argument("--data", default="", help="skip the scan and render from a JSON summary saved earlier with --out")
    return p.parse_args()


MODEL_RE = re.compile(r"claude-(opus|sonnet|haiku|fable)-(\d+)(?:-(\d{1,2}))?(?:-\d{8})?$")


def pretty_model(m):
    x = MODEL_RE.match(m or "")
    if not x:
        return None
    fam, major, minor = x.group(1).capitalize(), x.group(2), x.group(3)
    return fam + " " + major + ("." + minor if minor else "")


def local(ts):
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    except Exception:
        return None


def collect(args):
    files = glob.glob(os.path.join(args.projects, "**", "*.jsonl"), recursive=True)
    seen_msg, seen_uuid = set(), set()
    tok = collections.Counter()
    models, tools, bash, skills, slash = (collections.Counter() for _ in range(5))
    exts = collections.Counter()
    edited = set()
    months, hours, weekdays, days = (collections.Counter() for _ in range(4))
    day_sessions = collections.defaultdict(set)
    bucket_sessions = collections.defaultdict(set)
    sessions = set()
    prompts = words = interrupts = 0
    agent_calls = 0
    subagent_files = 0
    year = args.year

    for fp in files:
        sub = "subagents" in fp.replace("\\", "/")
        counted_sub = False
        try:
            fh = open(fp, encoding="utf-8", errors="ignore")
        except OSError:
            continue
        with fh:
            for line in fh:
                if not line.startswith("{") or ('"assistant"' not in line and '"user"' not in line):
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                typ = d.get("type")
                if typ not in ("assistant", "user"):
                    continue
                lt = local(d.get("timestamp") or "")
                if not lt or lt.year != year:
                    continue
                sid = d.get("sessionId")
                msg = d.get("message") or {}
                side = sub or d.get("isSidechain")
                if sub and not counted_sub:
                    subagent_files += 1
                    counted_sub = True
                if typ == "assistant":
                    mid = msg.get("id")
                    if not mid or mid in seen_msg:
                        continue
                    seen_msg.add(mid)
                    name = pretty_model(msg.get("model"))
                    if name:
                        models[name] += 1
                    u = msg.get("usage") or {}
                    for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
                        if isinstance(u.get(k), int):
                            tok[k] += u[k]
                    months[lt.month] += 1
                    hours[lt.hour] += 1
                    weekdays[lt.weekday()] += 1
                    days[lt.date().isoformat()] += 1
                    if sid and not side:
                        sessions.add(sid)
                        day_sessions[lt.date().isoformat()].add(sid)
                        bucket_sessions[lt.strftime("%Y-%m-%d %H:") + str(lt.minute // 10)].add(sid)
                    for c in msg.get("content") or []:
                        if not isinstance(c, dict) or c.get("type") != "tool_use":
                            continue
                        n = c.get("name", "")
                        inp = c.get("input") or {}
                        if n.startswith("mcp__"):
                            parts = n.split("__")
                            tools["MCP: " + (parts[1] if len(parts) > 2 and len(parts[1]) < 28 else "connector")] += 1
                        else:
                            tools[n] += 1
                        if n == "Skill":
                            skills[str(inp.get("skill"))] += 1
                        elif n in ("Agent", "Task"):
                            agent_calls += 1
                        elif n in ("Bash", "PowerShell"):
                            cmd = re.sub(r"^(cd [^&;]+(&&|;)\s*)+", "", str(inp.get("command", "")).strip())
                            v = os.path.basename(cmd.split()[0].strip("&'\"")).lower() if cmd.split() else ""
                            if re.match(r"^[a-z][a-z0-9._-]{0,24}$", v) and v not in ("for", "if", "export", "then", "do", "echo", "cd", "set", "while"):
                                bash[v] += 1
                        elif n in ("Edit", "Write", "MultiEdit"):
                            p = str(inp.get("file_path", ""))
                            if p:
                                edited.add(p.lower())
                                exts[os.path.splitext(p)[1].lower() or "(none)"] += 1
                else:
                    if d.get("isMeta") or side:
                        continue
                    uid = d.get("uuid")
                    if uid in seen_uuid:
                        continue
                    seen_uuid.add(uid)
                    content = msg.get("content")
                    if isinstance(content, list):
                        if any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
                            continue
                        content = " ".join(c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text")
                    if not isinstance(content, str) or not content.strip():
                        continue
                    m = re.search(r"<command-name>/?([^<]+)</command-name>", content)
                    if m:
                        slash["/" + m.group(1).strip()] += 1
                        prompts += 1
                        continue
                    if content.startswith("[Request interrupted"):
                        interrupts += 1
                        continue
                    if content.lstrip().startswith("<") or "system-reminder" in content[:200]:
                        continue
                    prompts += 1
                    words += len(re.findall(r"\w+", content[:8000]))

    # streak of consecutive active days
    best = cur = 0
    prev = None
    for ds in sorted(days):
        d0 = dt.date.fromisoformat(ds)
        cur = cur + 1 if prev and (d0 - prev).days == 1 else 1
        best = max(best, cur)
        prev = d0

    assistant = len(seen_msg)
    top_day = max(days.values()) if days else 0
    per_day = [len(v) for v in day_sessions.values()]
    return {
        "year": year,
        "range": {"first": min(days) if days else None, "last": max(days) if days else None},
        "sessions": len(sessions),
        "prompts": prompts,
        "words": words,
        "interrupts": interrupts,
        "responses": assistant,
        "tokens": {"output": tok["output_tokens"], "input": tok["input_tokens"],
                   "cache_read": tok["cache_read_input_tokens"], "cache_write": tok["cache_creation_input_tokens"]},
        "models": [{"name": k, "count": v, "share": round(100 * v / max(1, assistant))} for k, v in models.most_common(5)],
        "tools": tools.most_common(10),
        "bash": bash.most_common(10),
        "skills": skills.most_common(10),
        "slash": slash.most_common(10),
        "edits": {"count": sum(exts.values()), "files": len(edited), "ext": exts.most_common(6)},
        "months": [[m, months.get(m, 0)] for m in range(1, 13)],
        "hours": [hours.get(h, 0) for h in range(24)],
        "weekdays": [weekdays.get(w, 0) for w in range(7)],
        "active_days": len(days),
        "streak": best,
        "top_day_responses": top_day,
        "agents": {
            "peak_parallel": max((len(v) for v in bucket_sessions.values()), default=0),
            "max_sessions_day": max(per_day, default=0),
            "avg_sessions_day": round(sum(per_day) / max(1, len(per_day)), 1),
            "subagents": max(subagent_files, agent_calls),
        },
    }


def git(repo, *a):
    try:
        return subprocess.run(["git", "-C", repo] + list(a), capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=600).stdout
    except Exception:
        return ""


def collect_git(args):
    if not args.repo:
        return None
    total = coauth = added = removed = 0
    prs = None
    for repo in args.repo:
        if not git(repo, "rev-parse", "--git-dir").strip():
            print("warning: %s is not a git repo, skipped" % repo, file=sys.stderr)
            continue
        author = args.author or git(repo, "config", "user.email").strip() or git(repo, "config", "user.name").strip()
        rng = ["--since", "%d-01-01" % args.year, "--until", "%d-12-31T23:59:59" % args.year, "--author", author, "-i", "--no-merges"]
        ref = [args.branch] if args.branch else []
        # One pass: header (author date + subject + body) then numstat. A cherry-pick keeps the author
        # date and subject, so the same change on two branches is counted once.
        out = git(repo, "log", *ref, *rng, "--numstat", "--date=iso-strict", "--format=%x1e%ad%x1f%s%x1f%b%x1d")
        seen = set()
        for rec in out.split("\x1e"):
            if "\x1d" not in rec:
                continue
            head, stat = rec.split("\x1d", 1)
            date, subject, body = (head.split("\x1f") + ["", ""])[:3]
            if (date, subject) in seen:
                continue
            seen.add((date, subject))
            total += 1
            if re.search(r"co-authored-by:\s*claude", body, re.I):
                coauth += 1
            a = r = 0
            for ln in stat.splitlines():
                parts = ln.split("\t")
                if len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit():
                    a += int(parts[0]); r += int(parts[1])
            if a + r < 20000:  # skip generated / vendored bulk commits
                added += a; removed += r
        if args.prs:
            try:
                slug = subprocess.run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"], cwd=repo,
                                      capture_output=True, text=True, timeout=60).stdout.strip()
                q = "repo:%s author:@me type:pr is:merged created:%d-01-01..%d-12-31" % (slug, args.year, args.year)
                n = subprocess.run(["gh", "api", "-X", "GET", "search/issues", "-f", "q=" + q, "--jq", ".total_count"],
                                   capture_output=True, text=True, timeout=60).stdout.strip()
                prs = (prs or 0) + int(n)
            except Exception:
                pass
    return {"commits": total, "coauthored": coauth, "coauthored_pct": round(100 * coauth / total) if total else 0,
            "added": added, "removed": removed, "prs_merged": prs}


def persona(s):
    """Pick an archetype from how the year was spent. Keys are translated in the template."""
    t = dict(s["tools"])
    total = sum(t.values()) or 1
    share = lambda *names: sum(t.get(n, 0) for n in names) / total
    orchestration = share("Monitor", "Agent", "Task", "SendMessage", "MCP: ccd_session_mgmt", "MCP: ccd_session", "MCP: scheduled-tasks", "TaskCreate")
    reading = share("Read", "Grep", "Glob", "WebSearch", "WebFetch")
    editing = share("Edit", "Write", "MultiEdit")
    browsing = share("MCP: claude-in-chrome", "MCP: Claude_Browser", "MCP: playwright")
    night = sum(s["hours"][h] for h in (21, 22, 23, 0, 1, 2)) / max(1, sum(s["hours"]))
    a = s["agents"]
    scores = {
        "conductor": orchestration * 4 + min(1, a["peak_parallel"] / 10) * 0.4,
        "detective": reading * 1.4,
        "artisan": editing * 2.2,
        "operator": share("Bash", "PowerShell") * 0.9,
        "explorer": browsing * 5,
        "nightowl": night * 1.6,
    }
    return max(scores, key=scores.get)


def find_ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def render_video(html, out, fps):
    """Film the page's story mode frame by frame.

    In #video mode the page runs on a virtual clock: each __step() moves the starfield, the story
    timer, the counters and every CSS animation forward by exactly one frame, so the film is smooth
    however slow each screenshot is.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("--video needs Playwright:\n  pip install playwright\n  python -m playwright install chromium")
    ff = find_ffmpeg()
    if not ff:
        sys.exit("--video needs ffmpeg: install it on PATH, or run  pip install imageio-ffmpeg")
    if out.lower().endswith(".webm"):
        codec = ["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "30", "-pix_fmt", "yuv420p"]
    else:
        codec = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    enc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-"]
                           + codec + ["-r", str(fps), out], stdin=subprocess.PIPE)
    frames = 0
    print("Filming the story (about 35s of video)...", file=sys.stderr)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 540, "height": 960}, device_scale_factor=2)  # 1080x1920 frames
        page.goto(pathlib_uri(html) + "#video")
        page.wait_for_function("window.__ready === true", timeout=30000)
        page.evaluate("window.__start()")
        while frames < fps * 120:
            done = page.evaluate("dt => window.__step(dt)", 1000.0 / fps)
            enc.stdin.write(page.screenshot(type="jpeg", quality=92))
            frames += 1
            if frames % (fps * 5) == 0:
                print("  %ds filmed" % (frames // fps), file=sys.stderr)
            if done:
                break
        browser.close()
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed to encode the video")
    print("Video written to %s (%.1fs, 1080x1920)" % (os.path.abspath(out), frames / fps), file=sys.stderr)


def pathlib_uri(path):
    import pathlib
    return pathlib.Path(path).resolve().as_uri()


def main():
    args = parse_args()
    if args.data:
        with open(args.data, encoding="utf-8") as f:
            s = json.load(f)
    else:
        s = collect(args)
        if not s["responses"]:
            sys.exit("No Claude Code activity found for %d in %s" % (args.year, args.projects))
        s["git"] = collect_git(args)
        s["persona"] = persona(s)
        s["lang"] = args.lang
        s["name"] = args.name
        s["categories"] = [c.strip() for c in args.categories.split(",") if c.strip()][:8]
    text = json.dumps(s, ensure_ascii=False, indent=1)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    elif not args.data:
        print(text)
    html = args.html
    if args.video and not html:
        html = os.path.join(tempfile.mkdtemp(prefix="wrapped-"), "wrapped.html")
    if html:
        with open(TEMPLATE, encoding="utf-8") as f:
            page = f.read()
        page = page.replace("__WRAPPED_DATA__", json.dumps(s, ensure_ascii=False).replace("</", "<\\/"))
        with open(html, "w", encoding="utf-8") as f:
            f.write(page)
        if args.html:
            print("Wrapped page written to " + os.path.abspath(html), file=sys.stderr)
    if args.video:
        render_video(html, args.video, args.fps)


if __name__ == "__main__":
    main()
