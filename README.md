# trip-planner-dashboard

Give an AI assistant your trip, dates, places, commitments and preferences, and get back a plan with a transport option for every leg, a stay shortlist per city, local Google Maps routes, and a cost summary. It checks your dates for clashes before researching, and it never books anything.

There are two ways to use it. Pick one.

## 1. Claude: the full dashboard

Use `claude-skill/`. It includes a script that builds a real dashboard page, a calendar file (`.ics`), a PDF and a cost table, and Claude runs that script itself.

- **claude.ai or the Claude desktop app:** zip the contents of `claude-skill/` so `SKILL.md` is at the top of the zip, not inside an extra folder. Go to Settings, then Capabilities, then Skills, and upload it. Turn on code execution and web search.
- **Claude Code:** copy `claude-skill/` to `~/.claude/skills/trip-planner-dashboard/`. It loads automatically in every project after that.

## 2. Every other AI tool: one file, paste and go

Use `universal.md`. It is one self-contained instructions file with no script and no dependencies, so it works the same way in any chat: ChatGPT, Gemini, Lovable, Cursor, or anything else with a box for custom instructions or a system prompt.

1. Open `universal.md` and copy everything in it.
2. Paste it wherever that tool takes instructions: a custom GPT's instructions, a Gemini Skill, a Lovable skill, a Cursor rule, or just the first message of a plain chat.
3. Describe your trip. For example:

   > Plan a trip from city A on date X to city B on date Y, with a commitment in city B on date Z. Trains only, sleeper class. Stay near the main venue.

You'll get the plan as readable text: a timeline with linked transport options, a stay shortlist, local routes, and a cost summary. It won't produce a dashboard page, a calendar file or a PDF, because those need code running somewhere, and `universal.md` is built to work with nothing but text in and text out.

A few tools (Cursor, GitHub Copilot, Codex, and others that read repo files automatically) will also pick up `universal.md` on their own if you open this whole repo as a project, through `AGENTS.md` and `GEMINI.md`. You don't need to do anything extra for those.

## Running the Claude script yourself

```
python3 claude-skill/scripts/build_trip.py --in trip.json --out trip_out
python3 claude-skill/scripts/build_trip.py --in trip.json --check-only   # clash check only
```

Python 3.8 or newer, standard library only. The PDF step needs WeasyPrint or Chromium and is skipped with a note if neither is installed. Open `dashboard.html` in any browser, and import `trip.ics` into Google, Apple or Outlook calendar. The `trip.json` format is in `claude-skill/references/schema.md`, with an example at `claude-skill/assets/example-trip.json`.

## What is inside

- `claude-skill/`: the Claude skill — `SKILL.md`, `scripts/build_trip.py`, `references/`, `assets/example-trip.json`
- `universal.md`: the one-file version for every other tool
- `AGENTS.md`, `GEMINI.md`, `CLAUDE.md`: pointers for tools that read repository files automatically

## Limits

Live seat and room availability can't be checked by search, so confirm on the booking site before paying. Timings come from search results and can be out of date. The Claude skill has been tested; `universal.md` has not yet been tried across every tool it's written for.

## License

MIT. See `LICENSE`.
