# skills

A personal collection of agent skills for Claude Code.

## Layout

- Each skill is one folder at the root of this repo. The folder contains a `SKILL.md` file.
- All files of a skill stay in its folder. If a skill uses subagents, their files are in `<skill>/agents/`.
- If many skills come from one source repo, the license file of that repo is in `licenses/<source>/`.

## Skills

| Skill | Source | Version | License |
|---|---|---|---|
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | 4.13.1 (commit `fd00b34`, 2026-12-04) | Apache-2.0 |
| 39 skills, see [Notes for the Matt Pocock skills](#notes-for-the-matt-pocock-skills) | [mattpocock/skills](https://github.com/mattpocock/skills) | 1.3.2 (commit `bbadaa6`, 2026-11-27) | MIT |
| 68 skills, see [Notes for the pstack skills](#notes-for-the-pstack-skills) | [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude) | 0.9.176 (commit `ba33fc8`, 2026-12-05) | MIT |

## Install on a machine

Use symbolic links. Then the repo stays the single source of the skill files.

1. Clone this repo.
2. Link the skills and the agents. The script skips each skill that an installed plugin provides.

   ```bash
   tools/link-skills.sh
   ```

   The script removes an old link of such a skill, if the link points into this repo. Run it again after each plugin install or update.

3. Start a new Claude Code session. Then the skills are available.

## Notes for `impeccable`

- The skill files come from the `plugin/skills/impeccable` folder of the source repo. That build uses `${CLAUDE_SKILL_DIR}`, so it works from a global install.
- The agent files in `impeccable/agents/` come from the `.claude/agents` folder of the source repo.
- One local change: in `impeccable/agents/impeccable-asset-producer.md`, the path `.claude/skills/impeccable/` is now `~/.claude/skills/impeccable/`.
- The skill uses a native engine binary. The launcher (`impeccable/scripts/impeccable`) downloads it to `~/.impeccable/bin/` on the first run and verifies its checksum.
- The plugin hooks of the source repo are not installed. Thus the design detector does not run automatically after each edit.
- `impeccable/LICENSE` and `impeccable/NOTICE.md` are the license and notice files of the source repo.

## Notes for the Matt Pocock skills

- The skill files come from the `skills/<bucket>/<skill>` folders of the source repo. There are no local changes.
- The source repo groups the skills into buckets. This repo keeps each skill at the root, because some skills refer to others with paths such as `../retro/SKILL.md`.
- `licenses/mattpocock-skills/LICENSE` is the license file of the source repo.
- The `deprecated` bucket of the source repo is not here.
- The skills have no subagents. The file `<skill>/agents/openai.yaml` is metadata for Codex, and Claude Code ignores it.
- The hooks of `git-guardrails-claude-code` are not installed. The skill installs them when you run it.
- Run `/setup-matt-pocock-skills` one time in each project repo. It sets the issue tracker, the triage labels, and the docs folder that the other skills use.
- The `mattpocock-skills` plugin is the channel for the 27 skills in its `plugin.json`. The plugin updates itself. `tools/link-skills.sh` does not link these skills, so each skill shows one time. The copies in this repo are a backup.

The table shows the bucket of each skill.

| Bucket | Meaning in the source repo | Skills |
|---|---|---|
| `engineering` | Daily code work. The plugin includes these. | `ask-matt`, `code-review`, `codebase-design`, `diagnosing-bugs`, `domain-modeling`, `grill-with-docs`, `implement`, `implement-spec`, `improve-codebase-architecture`, `pr`, `prototype`, `research`, `retro`, `setup-matt-pocock-skills`, `tdd`, `to-spec`, `to-tickets`, `triage`, `wayfinder`, `wizard` |
| `productivity` | Daily workflow tools that are not for code. The plugin includes these. | `grill-me`, `grilling`, `handoff`, `teach`, `to-questionnaire`, `wait-what`, `writing-for-agents` |
| `misc` | Skills that the author uses rarely. | `git-guardrails-claude-code`, `migrate-to-shoehorn`, `scaffold-exercises`, `setup-pre-commit` |
| `in-progress` | Beta skills. | `chief-of-staff`, `claude-handoff`, `loop-me`, `setup-ts-deep-modules`, `software-factory`, `writing-beats`, `writing-fragments`, `writing-shape` |

## Notes for the pstack skills

- pstack is Lauren Tan's (poteto) skill stack for Cursor, from [cursor/plugins](https://github.com/cursor/plugins/tree/main/pstack). This repo uses the Claude Code port by Michael Denyer.
- All pstack skills have the prefix `potato-`, for example `potato-architect`. Type `/potato` to see them in the menu.
- The 24 `potato-principle-*` skills set `user-invocable: false`. They do not show in the menu. `potato-poteto-mode` loads them when they apply.
- The skill files come from the `plugins/pstack/skills` folder of the source repo.
- The agent files in `potato-poteto-mode/agents/` come from the `plugins/pstack/agents` folder of the source repo.
- `licenses/pstack-claude/` has the license and notice files of the source repo.
- Start with `/potato-poteto-mode`. It selects the correct workflow for the task. `/potato-poteto-help` lists the skills.
- Run `/potato-setup-pstack` one time to write the model sheet `~/.claude/pstack-models.md`. It loads through `CLAUDE.md`.
- The plugin hooks of the source repo are not installed. Thus the SessionStart hook does not tell Claude to use `potato-poteto-mode` automatically.
- Do not also install the `pstack` plugin. If you install the two, each skill shows two times.

The script [`tools/localize-pstack.py`](tools/localize-pstack.py) makes all local changes. Do not edit the pstack folders by hand. The script makes these changes:

1. It copies each skill to `potato-<name>`. It changes the `name:` fields, the relative links, the slash commands, and the skill names in the Markdown files.
2. It removes the `pstack:` prefix from the agent names, for example `pstack:poteto-agent`. Agents in `~/.claude/agents/` have no prefix.
3. In `potato-poteto-mode/agents/poteto-agent.md`, the agent first reads `~/.claude/skills/potato-poteto-mode/SKILL.md`. Then it searches the plugin cache.

To update the pstack skills, do these steps:

1. Clone the source repo to a temporary folder.
2. Run the script on the plugin folder of the clone.

   ```bash
   python3 tools/localize-pstack.py /path/to/pstack-claude/plugins/pstack
   ```

3. Link the new skills and agents. Run `tools/link-skills.sh`.
4. Update the version in the table above.

## Checks

Run this command from the repo root before each commit that changes a skill file:

```bash
python3 tools/check-skills.py
```

The script needs Python 3 and no other package. It checks the frontmatter of each `SKILL.md`, the script paths and the relative links in the Markdown files, the skill counts in this README, and the relative imports in the `.mjs` and `.py` files. The GitHub workflow `.github/workflows/check.yml` runs it on each pull request and on each push to `main`.

## Update a skill

1. Get the new version from the source repo.
2. Replace the skill folder, with its `agents/` folder.
3. Apply the local changes again.
4. Update the version in the table above.
