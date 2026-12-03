# Story video (9:16, Instagram / TikTok)

Use this when the user wants their Wrapped as a video. It turns the same `wrapped.json` into a
~33-second vertical film.

## Where to make it

- **Default: `--video`.** `wrapped_stats.py --data wrapped.json --video claude-wrapped.mp4` films the page's
  `#video` mode (story mode on a virtual clock, no page chrome) in headless Chromium and encodes an
  H.264 MP4. It follows this spec already; no extra work is needed.
- **An artifact type that makes video** (for example a "Motion" type, found with the Artifact tool's
  `quickstart` / types listing): create one from the type, follow its own instructions for files and
  stores, and use the spec below for the content. That type's rules win over this file where they differ.
- **Neither available** (no Playwright and the user does not want to install it): open the Wrapped page
  with `#story` on a phone-sized window and record the screen.

## Film spec

- 1080 x 1920, 30 fps, background `#060A1C`.
- Fonts: Chakra Petch (display), IBM Plex Sans (body), JetBrains Mono (labels).
- Palette: `#060A1C` ground, `#38C8FF` main, `#E8EEF8` text, `#FF8A3D` accent, `#4BE3A0` green.
- **Safe zones**: keep all text out of the top 250 px, the bottom 420 px and the right 120 px - the
  apps draw their own buttons and captions there.
- **Continuous backdrop**: the starfield drift and the perspective-grid "road" are computed from film
  time (scene start + local time), never from scene-local time, so they do not jump back at each cut.
- Planets only in the intro and the persona scene. Rings only on large planets.
- No flashing faster than three times a second. No other company's logo, including Claude's or
  Anthropic's; use the original console-tile mark (cyan rounded square, dark chevron and cursor).

## Scenes

| Scene | Length | Stat | Animated element |
|---|---|---|---|
| intro | 3 s | "Tu {year} con Claude" | ringed planet, title types in |
| sesiones | 3.5 s | sessions, prompts | chat bubbles: user bubble, typing dots, reply |
| tokens | 4 s | output tokens, ≈ novels | stack of books rising |
| modelos | 4 s | top model + share, top 5 bars | crown drops onto the champion, sparkles |
| categorias | 4 s | the user's genres | sticker tags popping in, alternating filled/outline |
| ritmo | 3.5 s | streak, active days | flame badge with gentle flicker and embers, counter |
| equipo | 3.5 s | peak parallel sessions | grid of agent consoles, LEDs and typing lines |
| commits | 3.5 s | commits, % co-written | ring filling, "Tú + Claude" chips |
| persona | 4.5 s | archetype | archetype icon, gradient name, "github.com/manuelids/claude-wrapped" call to action |

Skip a scene whose stat is missing (no git repo, no models) rather than showing a zero.

## Sound

Optional. A light 120 bpm groove (pluck, soft pad, bass) with a small hit on each scene's main number
and a bigger one on the persona reveal. Keep it short of the 33 s and fade out on the last bar.

## Privacy

Same rules as the page: counts only, no dates, no project / company / ticket names, no prompt text.
