# trip-planner-dashboard

A Claude skill that turns trip details into one link-rich plan. Give it dates, cities, fixed commitments and preferences, and it returns:

- a timeline with transport options for every leg, each linked to its source and to booking or route-search pages
- a stay shortlist per city with map links
- Google Maps routes for local travel
- a cost summary, a calendar file (.ics), a PDF, and a plain-text version of the plan

It checks your dates for clashes before researching, and it never books anything.

## Install

### Claude (claude.ai or desktop app)
1. Download this repo as a zip (Code, then Download ZIP).
2. Make sure `SKILL.md` is at the top level of the zip, not inside an extra folder.
3. Go to Settings, then Capabilities, then Skills, and upload the zip.
4. Turn on code execution and web search in the same settings.

### Claude Code
Copy the repo folder to `~/.claude/skills/trip-planner-dashboard/`. It then loads in every project.

### ChatGPT
Open a new chat and ask it to build a skill from `SKILL.md`, or paste its contents, then select Install. If that fails, paste `docs/single-file-prompt.md` as the instructions instead. Whether your plan can run the script is unconfirmed, so expect a text plan with links unless you attach the script and ask it to run.

### Gemini
Create a Skill in the Gemini web app and paste `docs/single-file-prompt.md` as its instructions. Gemini won't run the script, so you get a text plan. Run the script yourself for the calendar and PDF.

### Cursor
Clone the repo into `.cursor/skills/trip-planner-dashboard/` in your project, or `~/.cursor/skills/trip-planner-dashboard/` for all projects. Cursor can run the script, so this gives the full dashboard.

### Lovable
In Workspace settings, go to Skills and import the GitHub URL or upload the zip. Lovable's docs don't confirm that bundled scripts run, so expect a text plan and run the script yourself.

### Any other tool
- If it reads `AGENTS.md` (Codex, Copilot, Windsurf and others), open this repo as the project.
- If it has a custom instructions box, paste `docs/single-file-prompt.md`.
- Otherwise, paste that file at the start of a chat.

Full details are in [`docs/SETUP.md`](docs/SETUP.md).

## Use

Describe your trip in plain words. For example:

> Plan a trip from city A on date X to city B on date Y, with a commitment in city B on date Z. Trains only, sleeper class. Stay near the main venue.

The assistant asks for anything missing, researches the options, and builds the outputs.

To run the builder yourself:

```
python3 scripts/build_trip.py --in trip.json --out trip_out
python3 scripts/build_trip.py --in trip.json --check-only     # clash check only
```

Python 3.8 or newer, standard library only. The PDF needs WeasyPrint or Chromium and is skipped if neither is installed. Open `dashboard.html` in any browser, and import `trip.ics` into Google, Apple or Outlook calendar.

## What is inside

- `SKILL.md`: the workflow, tool-adaptation table and honesty rules
- `scripts/build_trip.py`: clash check, dashboard, plain-text plan, calendar, costs, PDF
- `references/sources.md`: where to search by region
- `references/schema.md`, `references/trip.schema.json`: the `trip.json` format
- `assets/example-trip.json`: a worked six-leg example
- `docs/SETUP.md`, `docs/single-file-prompt.md`: per-tool setup and a paste-in version of the instructions
- `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.cursor/rules/`: pointers to `SKILL.md`

## Limits

Live seat and room availability can't be checked, so confirm on the booking site before paying. Timings come from search results and can be out of date. The workflow has been tested in Claude only; other tools may produce a text plan instead of the full dashboard.

## License

MIT. See `LICENSE`.
