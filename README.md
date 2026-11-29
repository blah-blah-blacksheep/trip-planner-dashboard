# trip-planner-dashboard

An instruction pack that turns trip details into one link-rich plan. Give it dates, cities, fixed commitments and preferences, and it returns:

- a timeline with transport options for every leg, each linked to its source and to booking or route-search pages
- a stay shortlist per city with map links
- Google Maps routes for local travel
- a cost summary, a calendar file (.ics), a PDF, and a plain-text version of the plan

It checks your dates for clashes before researching, and it never books anything.

## Works with

The workflow lives in one file, `SKILL.md`, written without tool-specific commands. Small config files point each tool at it.

| Tool | How it picks it up |
|---|---|
| Claude (claude.ai, Claude Code, Agent SDK) | Install as a skill (upload the folder as a zip, or copy it to `~/.claude/skills/trip-planner-dashboard/`) |
| OpenAI Codex, Cursor, GitHub Copilot, Gemini CLI and other agent tools | Open this repo as the project; they read `AGENTS.md`, `.github/copilot-instructions.md`, `GEMINI.md` or `.cursor/rules/` |
| ChatGPT, Gemini app, other chat apps | Paste the contents of `SKILL.md` into a custom GPT, Gem or project instructions, or at the start of a chat, and attach the `scripts` and `references` files if the app accepts uploads |

What changes by tool is capability, not the plan. `SKILL.md` has a table for each case:
- **No web search:** you paste timetable text, or the plan is built from generated links and every option is marked unverified.
- **No code execution:** the assistant writes `trip.json` and a plain-text plan, and you run the script yourself.
- **Text-only chat:** you get `plan.md`, the same plan as markdown.

Smaller or older models may skip steps. The steps are numbered and the clash check comes first so a model that follows them in order still gets the important part right.

Exact steps for Claude, ChatGPT, Gemini, Cursor and Lovable, and a fallback for any other tool, are in [`docs/SETUP.md`](docs/SETUP.md). The self-contained prompt for chat-only tools is [`docs/single-file-prompt.md`](docs/single-file-prompt.md).

## Use

Ask in plain words, for example: "Plan Dec 1 to 14 in Bangalore, a wedding in Chennai on the 13th, then a film festival in Trivandrum. Trains or sleeper buses only." The assistant asks for anything missing, then researches and builds the outputs.

To run the builder yourself:

```
python3 scripts/build_trip.py --in trip.json --out trip_out
python3 scripts/build_trip.py --in trip.json --check-only     # clash check only
```

Python 3.8 or newer, standard library only. The PDF needs WeasyPrint or Chromium and is skipped if neither is installed.

## What is inside

- `SKILL.md`: the workflow, tool-adaptation table and honesty rules
- `scripts/build_trip.py`: clash check, dashboard, plain-text plan, calendar, costs, PDF
- `references/sources.md`: where to search by region
- `references/schema.md`, `references/trip.schema.json`: the `trip.json` format
- `assets/example-trip.json`: a worked six-leg trip
- `docs/SETUP.md`, `docs/single-file-prompt.md`: per-tool setup and a paste-in version of the instructions
- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.cursor/rules/`: pointers to `SKILL.md`

## Limits

Live seat and room availability is not visible to search, so confirm on the booking site before paying. Timings come from aggregator pages and can be out of date. Nothing here has been tested outside Claude; the other tools are supported by design and by their documented config files, so expect to adjust.

## License

MIT. See `LICENSE`.
