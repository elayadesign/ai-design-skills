# AI Design Skills

[![skills.sh](https://skills.sh/b/elayadesign/ai-design-skills)](https://skills.sh/elayadesign/ai-design-skills)

A growing collection of design skills for AI coding tools — Claude Code, Cursor, Codex, Windsurf, and anything else that reads a markdown rules file.

Each skill is a self-contained folder. Install the ones you need.

---

## Skills

| Skill | What it does |
|---|---|
| [`landing-page-design`](./skills/landing-page-design/SKILL.md) | Builds a landing page from scratch — intake questions, page structure, conversion copy, plus a full visual system (type, spacing, radius, motion) |
| [`figma-designer`](./skills/figma-designer/SKILL.md) | Designs inside Figma with real structure: spacing, radius and color variables, named text styles, auto layout, components with every state, and a Foundations frame that updates with the tokens |

More on the way. [Upgrading an existing site instead of building new?](https://github.com/elayadesign/redesign-skill) That one lives in its own repo since it predates this collection.

<a href="https://slopscan.co"><img src="./assets/slopscan-banner.png" alt="SlopScan: audit your existing site. Checks a live page against these same rules and hands your agent a fix prompt." width="100%"></a>

---

## Install

Uses the [skills CLI](https://skills.sh). Needs Node.js.

```bash
npx skills add elayadesign/ai-design-skills
```

It lists the skills in this repo and asks which ones to install and for which agents. Add flags to skip the prompts:

```bash
# one skill
npx skills add elayadesign/ai-design-skills --skill landing-page-design

# pick agents
npx skills add elayadesign/ai-design-skills -a claude-code -a cursor

# user-level instead of project-level
npx skills add elayadesign/ai-design-skills -g

# see what's available without installing
npx skills add elayadesign/ai-design-skills --list
```

Add `-y` to skip confirmations. Skills land in `.claude/skills/` for Claude Code and `.agents/skills/` for Cursor, Codex and other agents. Run `npx skills update` later to pull changes.

Then just ask, in plain language, for what the skill covers.

### Install as an agent plugin

The same two skills ship as a plugin for Claude Code and Codex.

**Claude Code**

```bash
/plugin marketplace add elayadesign/ai-design-skills
/plugin install ai-design-skills@ai-design-skills
```

On Claude Code 2.1.275 or later this works in one step:

```bash
/plugin install ai-design-skills --marketplace elayadesign/ai-design-skills
```

Update later with `/plugin update ai-design-skills` (or `claude plugin update ai-design-skills`), remove with `/plugin uninstall ai-design-skills`.

**Codex**

```bash
codex plugin marketplace add elayadesign/ai-design-skills
codex plugin add ai-design-skills@ai-design-skills
```

The plugin bundles both skills (`landing-page-design` and `figma-designer`). In Claude Code they are namespaced as `ai-design-skills:landing-page-design` and `ai-design-skills:figma-designer`; in Codex they are available as `landing-page-design` and `figma-designer`.

#### Prerequisites for figma-designer

The plugin only bundles the skill files. `figma-designer` adds design rules on top of the official Figma tooling, which still has to be installed separately:

- A Figma MCP server connected to your Figma account (the skill uses its `use_figma` and `search_design_system` tools).
- The official Figma skills: `figma-use` (load it before any `use_figma` call), plus `figma-generate-design` for full screens and pages and `figma-generate-library` for component libraries and tokens.

`landing-page-design` has no extra dependencies.

<details>
<summary><b>Manual install</b></summary>

Claude Code:

```bash
mkdir -p .claude/skills
git clone https://github.com/elayadesign/ai-design-skills.git /tmp/ai-design-skills
cp -r /tmp/ai-design-skills/skills/<skill-name> .claude/skills/
```

Cursor:

```bash
mkdir -p .cursor/rules
curl -o .cursor/rules/<skill-name>.md \
  https://raw.githubusercontent.com/elayadesign/ai-design-skills/main/skills/<skill-name>/SKILL.md
```

Or paste the file into **Settings → Rules for AI**.

Codex, Windsurf, other: copy the skill's `SKILL.md` into your tool's rules file.

| Tool | Path |
|---|---|
| Codex | `AGENTS.md` |
| Windsurf | `.windsurfrules` |
| Cline | `.clinerules` |
| Generic | paste into your system prompt |
</details>

<details>
<summary><b>Claude.ai (no terminal)</b></summary>

Download the skill's `SKILL.md` and upload it to a Project, or attach it to a chat and say *"follow this."*
</details>

---

## Make it yours

Every skill's design values (fonts, colors, spacing, motion) live in one section near the bottom of its file. Fork this repo, edit that section, and the rest of the skill follows automatically.

---

## Credits

`landing-page-design` adapts content realism and motion ideas from [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) by Leon Lin, MIT licensed. Details are at the end of [its SKILL.md](./skills/landing-page-design/SKILL.md#credits).

---

## License

MIT. Use it, fork it, ship it, sell what you build with it. No attribution needed.
