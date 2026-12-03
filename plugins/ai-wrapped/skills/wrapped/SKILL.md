---
name: wrapped
description: Build a Spotify-Wrapped-style year in review of the user's Claude Code usage - sessions, tokens, favourite model, work genres, streak, agent team, commits co-written with Claude and a persona archetype - as a shareable page with a 9:16 story mode, and optionally an Instagram/TikTok story video. Use when the user asks for their "Claude Wrapped", "AI Wrapped", "mi wrapped de IA", a year-in-review / recap of how they used Claude or Claude Code, or runs /ai-wrapped:wrapped.
---

# Claude Wrapped

Turns the user's local Claude Code history into a Wrapped page: a column of 9:16 cards (open it
with `#story` for an auto-advancing, Instagram-style story) in a dark "space HUD" look. Everything
is computed locally from `~/.claude/projects/**/*.jsonl` and, optionally, git.

## Steps

1. **Pick the parameters.** Do not interview the user; use these defaults and mention them in one line:
   - `--year`: the current year (use last year in January if the user means "my year").
   - `--lang`: `es` or `en`, matching the language the user writes in.
   - `--repo`: the current folder if it is a git repo; add any other repo the user names. Without a repo
     the commits card is skipped.
   - `--prs`: only if the user asks for PRs and `gh` is signed in.
   - `--name`: leave empty unless the user gives a name to show.
   - `--categories`: default `Code,Research,DevOps,Bug Fixing,Testing,Architecture`. These are shown as
     the user's "genres of the year" with no percentages. Replace them if the user names their own.
     Never try to classify sessions into them; they are labels the user picks.

2. **Run the script** (it lives in this skill's base directory):

   ```bash
   python "<skill dir>/scripts/wrapped_stats.py" --year 2026 --lang es --repo . \
     --out wrapped.json --html claude-wrapped.html
   ```

   Use `python3` where `python` is missing. It needs only the standard library. Write both outputs to
   the session's scratch folder when there is one, not into the user's repo.

3. **Check the numbers before showing them.** Read `wrapped.json` and sanity-check it (a year with
   zero sessions, a streak longer than the active days, a 0% co-authored figure when the user's commits
   carry `Co-Authored-By: Claude` all mean a wrong flag). Fix the flags and re-run rather than editing
   the HTML by hand.

4. **Deliver the page.**
   - If an `Artifact` tool is available, publish `claude-wrapped.html` as a private artifact (icon: `star`)
     and give the link. Tell the user `#story` at the end of the URL switches to story mode.
   - Otherwise give the absolute path of the HTML file and say to open it in a browser.

5. **Offer the video** in one line: a 9:16 story video for Instagram / TikTok (about 35 s, 1080x1920,
   30 fps, no sound). If the user wants it, render it from the summary you already checked, so the
   transcripts are not scanned again:

   ```bash
   python "<skill dir>/scripts/wrapped_stats.py" --data wrapped.json --video claude-wrapped.mp4
   ```

   It films the page's story mode frame by frame in headless Chromium and takes two to three minutes.
   It needs Playwright and ffmpeg. If the script stops with an install message, tell the user the exact
   commands it printed and ask before installing anything:

   ```bash
   pip install playwright && python -m playwright install chromium
   pip install imageio-ffmpeg        # only when ffmpeg is not on PATH
   ```

   Give the absolute path of the `.mp4` when it is done. An artifact type that makes video (such as a
   Motion type) is an alternative when the user wants a hand-made film with music; follow
   [references/story-video.md](references/story-video.md) for that.

## Privacy rules (always)

The page is meant to be shared publicly, so it carries counts only:

- No dates (no "your busiest day was 14 March"), no time zone, no clock times.
- No project, repo, company, ticket, branch, file or session names, and no prompt text or quotes.
- No custom agent or skill names that could reveal internal tooling; say "subagents" or "skills".
- No email or handle unless the user typed it as `--name`.
- Do not draw or imitate the Claude, Anthropic or any other company's logo. The co-author mark in the
  template is an original console tile; keep using it.

If the user asks to add a card, keep to these rules and to the look below.

## Look and copy

- Palette: ground `#060A1C`, main cyan `#38C8FF`, text `#E8EEF8`, accent orange `#FF8A3D`, green `#4BE3A0`.
- Fonts: Chakra Petch (display), IBM Plex Sans (body), JetBrains Mono (labels, `// eyebrow` prefix).
- One starfield and one perspective grid behind all cards, driven by global time, so the motion never
  restarts between cards. Planets only on the first and last card - more reads as repetitive.
- Every card has one animated element tied to its stat: chat bubbles (sessions), a growing stack of books
  (tokens), a crown that drops on the top model, sticker tags (genres), a flickering flame streak
  (streak), a grid of agent consoles with blinking LEDs (agent team), a Tú + Claude ring (commits), an
  archetype icon (persona).
- Write the copy in the user's language. Short lines, second person, celebratory, no jargon.
- Nothing may flash more than three times a second.

## Persona archetypes

`wrapped_stats.py` picks one from tool usage: `conductor` (many agents in parallel), `detective`
(reads and searches most), `artisan` (edits most), `operator` (terminal), `explorer` (browser
automation), `nightowl` (mostly late at night). The template holds the name, line and icon of each in
Spanish and English. If the user disagrees with theirs, set `"persona"` in the JSON and re-render
by running the script again with the same flags, or edit only the `"persona"` value inside the
injected data.
