# Setup by tool

The same folder works in every tool below. What differs is how you load it and whether the tool can run the Python script. Details were checked against each tool's docs in November 2026 and these products change often, so treat the steps as a starting point.

## Claude (claude.ai, Claude Code)
- **claude.ai or desktop:** zip the repo contents so `SKILL.md` is at the top, then Settings, Capabilities, Skills, upload. Code execution and web search must be on. Claude then runs the script and publishes the dashboard as a page.
- **Claude Code:** copy the folder to `~/.claude/skills/trip-planner-dashboard/` (all projects) or `.claude/skills/trip-planner-dashboard/` (one project). The folder name must match the skill name.

## ChatGPT
- Skills in ChatGPT use the same `SKILL.md` file. OpenAI's page says you can build one in chat ("Build me a skill...") or upload one made elsewhere, then select Install. Sharing depends on your workspace settings.
- I could not confirm which plans include skills, whether uploads accept a zip, or whether skills can run scripts. If uploading fails, create the skill in chat and paste `SKILL.md` as its instructions.
- Without script support, ChatGPT uses the "no code execution" path in `SKILL.md`: it writes the plan as text. If your plan has the Python tool (code interpreter), attach `scripts/build_trip.py` and the `references` folder to the chat and ask it to run the script.
- Turn on web search so it can check timings.

## Gemini
- Gemini's reusable instructions are called Skills (formerly Gems). Create one in the Gemini web app and paste the contents of `docs/single-file-prompt.md` as its instructions. This is the self-contained version, because Gemini skills do not run the repo's script.
- You can add files to a Skill, up to 100 MB total, including from Drive. Add `references/sources.md` and `assets/example-trip.json`.
- You can share a Skill with View or Edit permission.
- Expect the plan as text with links. For the calendar, PDF and dashboard page, run the script yourself (below), or use Gemini CLI, which reads `GEMINI.md` and can run it.

## Cursor
- Cursor loads Agent Skills from `.cursor/skills/` or `.agents/skills/` in the project, or `~/.cursor/skills/` for all projects. It also reads `.claude/skills/` and `.codex/skills/`.
- Clone this repo into one of those folders. The folder name must be `trip-planner-dashboard`, matching the `name` in `SKILL.md`.
- Cursor's agent can run scripts, so the full workflow works: it writes `trip.json`, runs `build_trip.py` and returns the files. Type `/` in Agent chat to call it by name.

## Lovable
- Lovable supports the same `SKILL.md` format. Workspace owners and admins add one under Workspace settings, Skills, by importing from a public GitHub repo, uploading a ZIP or a `.skill` file, or writing it by hand. Personal skills are under Account settings, Skills.
- Import this repo's URL, or upload a zip with `SKILL.md` at the top.
- Lovable's docs call bundled files references, templates or small scripts the instructions point to, and do not say they run. Assume the script does not run there. Lovable follows the text-plan path, and you can run the script yourself.
- Lovable builds web apps, so a good use is: have the plan produced as `trip.json`, then ask Lovable to build a page from it.

## Any other tool
1. If it reads `AGENTS.md` (OpenAI Codex, GitHub Copilot, Gemini CLI, Windsurf, Zed and many others), open this repo as the project. That is enough.
2. If it has a place for custom instructions or a system prompt, paste `docs/single-file-prompt.md`. It needs no other files.
3. If it has neither, paste `docs/single-file-prompt.md` at the start of a chat.

## Running the builder yourself
Save the assistant's `trip.json`, then:
```
python3 scripts/build_trip.py --in trip.json --out trip_out
```
You get `dashboard.html`, `plan.md`, `trip.ics`, `costs.md` and, if WeasyPrint or Chromium is installed, `trip.pdf`. Python 3.8 or newer, no packages. Open `dashboard.html` in any browser; import `trip.ics` into Google, Apple or Outlook calendar.
