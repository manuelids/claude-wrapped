# Claude Wrapped

Your year with Claude Code, Spotify-Wrapped style: sessions, tokens, your champion model, your
work "genres", your streak, your agent team, the commits you co-wrote with Claude and the
archetype that fits how you work. It renders as a shareable page with a 9:16 **story mode** for
Instagram / TikTok.

Everything is computed **on your machine** from your local Claude Code history
(`~/.claude/projects`) and, if you point it at one, a git repo. The page shows counts only: no
dates, no project or company names, no prompt text.

## Install (Claude Code plugin)

```
/plugin marketplace add manuelids/claude-wrapped
/plugin install claude-wrapped@claude-wrapped
```

Then run it:

```
/claude-wrapped:claude-wrapped
```

or just ask: *"make my Claude Wrapped"* / *"genera mi wrapped de IA"*. Claude runs the stats
script, checks the numbers, and gives you the page (as a private claude.ai artifact when that is
available). Ask for the video afterwards to get a 9:16 story film.

## Run it without Claude

The script needs only Python 3.8+ and the standard library:

```bash
git clone https://github.com/manuelids/claude-wrapped
cd claude-wrapped/plugins/claude-wrapped/skills/claude-wrapped
python scripts/wrapped_stats.py --lang en --repo ~/code/my-project --html ~/claude-wrapped.html
```

Open `claude-wrapped.html` in a browser; add `#story` to the URL for story mode (tap or arrow keys
to move, hold to pause).

| Flag | Default | What it does |
|---|---|---|
| `--year` | current year | Year to summarise |
| `--lang` | `es` | `es` or `en` copy |
| `--repo PATH` | none | Git repo for the commits card (repeatable) |
| `--author` | `git config user.email` | Whose commits to count |
| `--branch` | current HEAD | Branch to read in each repo (`--branch=--all` for every branch; cherry-picks count once) |
| `--prs` | off | Count your merged PRs with the `gh` CLI |
| `--name` | none | Name shown on the first card |
| `--categories` | `Code,Research,DevOps,Bug Fixing,Testing,Architecture` | Your "genres of the year" |
| `--projects` | `~/.claude/projects` | Where the Claude Code transcripts live |
| `--out` | stdout | Where to write the JSON summary |
| `--html` | none | Where to write the page |

## Cards

1. Intro
2. Sessions - conversations, prompts, words you wrote
3. Tokens - tokens Claude wrote, in novels
4. Models - your champion model and the top five
5. Genres - the kinds of work you did together
6. Streak - longest run of consecutive days, months at a glance
7. Agent team - most Claude sessions running at once, subagents launched
8. Commits - commits this year and the share co-authored by Claude (needs `--repo`)
9. Persona - The Conductor, The Detective, The Artisan, The Operator, The Explorer or The Night Owl

## En español

Instala el plugin con los dos comandos de arriba y escribe `/claude-wrapped:claude-wrapped` o
pídele a Claude *"genera mi wrapped de IA"*. Todo se calcula en tu equipo y la página solo muestra
números: sin fechas, sin nombres de proyectos ni empresas.

## License

MIT
