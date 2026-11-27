#!/usr/bin/env python3
"""Copy the pstack skills into this repo and apply the local changes.

Usage: python3 tools/localize-pstack.py <pstack-claude clone>/plugins/pstack

The script:
1. Removes the old potato-* pstack folders that it made before.
2. Copies each skill to potato-<name>, at the root of this repo.
3. Copies the agents to potato-poteto-mode/agents/.
4. Changes the skill names and the references in the Markdown files.
   It keeps the model sheet roles and the phrases in KEEP_PROSE.
5. Uses plain agent names, because ~/.claude/agents has no pstack: prefix.
6. Makes poteto-agent read the skill from ~/.claude/skills first.

Run it again after each update of the source repo.
"""
import pathlib
import re
import shutil
import sys

PREFIX = "potato-"
REPO = pathlib.Path(__file__).resolve().parent.parent
MARKER = ".pstack-localized"
# Prose that names a thing other than a skill of this repo.
KEEP_PROSE = [
    "Cursor's built-in /babysit",
    "Layered technical-writing standard",
]


def main(src: pathlib.Path) -> None:
    skills = sorted(p.name for p in (src / "skills").iterdir() if (p / "SKILL.md").is_file())
    agents = sorted(p.stem for p in (src / "agents").glob("*.md"))

    # 1. Remove the folders that an earlier run made.
    for old in REPO.glob(f"{PREFIX}*/{MARKER}"):
        shutil.rmtree(old.parent)

    # 2. and 3. Copy the skills and the agents.
    for name in skills:
        dest = REPO / (PREFIX + name)
        if dest.exists():
            sys.exit(f"{dest} exists and is not from this script. Stop.")
        shutil.copytree(src / "skills" / name, dest, ignore=shutil.ignore_patterns(".DS_Store"))
        (dest / MARKER).write_text("Made by tools/localize-pstack.py. Do not edit by hand.\n")
    agent_dir = REPO / (PREFIX + "poteto-mode") / "agents"
    agent_dir.mkdir()
    for name in agents:
        shutil.copy2(src / "agents" / f"{name}.md", agent_dir)

    # 4. and 5. Change the names in the Markdown files.
    by_length = sorted(skills, key=len, reverse=True)
    alt = "|".join(map(re.escape, by_length))
    agent_alt = "|".join(map(re.escape, sorted(agents, key=len, reverse=True)))
    hyphenated = "|".join(re.escape(n) for n in by_length if "-" in n)
    rules = [
        # Agents: pstack:poteto-agent -> poteto-agent.
        (re.compile(rf"pstack:({agent_alt})(?![\w-])"), r"\1"),
        # Skills with the plugin prefix: pstack:how -> potato-how.
        (re.compile(rf"pstack:({alt})(?![\w-])"), PREFIX + r"\1"),
        # Front matter: name: how -> name: potato-how.
        (re.compile(rf"^name: ({alt})$", re.M), "name: " + PREFIX + r"\1"),
        # Relative links: ../how/ -> ../potato-how/.
        (re.compile(rf"(\.\./)({alt})(?=[/)#])"), r"\1" + PREFIX + r"\2"),
        # Slash commands: /how -> /potato-how.
        (re.compile(rf"(?<![\w/.~$}}-])/({alt})(?![\w/-])"), "/" + PREFIX + r"\1"),
        # Code spans and bold names: `how`, **how**.
        (re.compile(rf"(`|\*\*)({alt})(\1)"), r"\1" + PREFIX + r"\2\3"),
        # Other hyphenated names in prose: poteto-mode -> potato-poteto-mode.
        (re.compile(rf"(?<![\w/.-])({hyphenated})(?![\w-])"), PREFIX + r"\1"),
    ]
    # Text that keeps its words. The model sheet roles must match sheet.awk.
    sheet = (src / "skills" / "setup-pstack" / "scripts" / "sheet.awk").read_text()
    keep = re.findall(r'roles\[\+\+n\] = "([^"]+)"', sheet)
    if not keep:
        sys.exit("No roles found in sheet.awk. Update the role search in this script.")
    keep += KEEP_PROSE
    for name in skills:
        for path in (REPO / (PREFIX + name)).rglob("*.md"):
            text = path.read_text()
            new = text
            for i, phrase in enumerate(keep):
                new = new.replace(phrase, f"\0{i}\0")
            for pattern, repl in rules:
                new = pattern.sub(repl, new)
            for i, phrase in enumerate(keep):
                new = new.replace(f"\0{i}\0", phrase)
            if new != text:
                path.write_text(new)

    # 6. poteto-agent reads the skill from ~/.claude/skills first.
    agent = agent_dir / "poteto-agent.md"
    text = agent.read_text()
    old = "search `${CLAUDE_CODE_PLUGIN_CACHE_DIR:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins}/` for"
    new = (
        f"read `${{CLAUDE_CONFIG_DIR:-$HOME/.claude}}/skills/{PREFIX}poteto-mode/SKILL.md` if it exists. "
        "Otherwise search `${CLAUDE_CODE_PLUGIN_CACHE_DIR:-${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins}/` for"
    )
    if old not in text:
        sys.exit("The fallback text in poteto-agent.md changed. Update step 6 of this script.")
    agent.write_text(text.replace(old, new))

    print(f"{len(skills)} skills and {len(agents)} agents copied.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(pathlib.Path(sys.argv[1]).resolve())
