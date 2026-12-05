#!/usr/bin/env bash
# Link the skills and agents of this repo into ~/.claude.
# Skip each skill that an installed plugin already provides.
# Remove the old link of such a skill, if the link points into this repo.
#
# Usage: tools/link-skills.sh
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS_DIR="$HOME/.claude/skills"
AGENTS_DIR="$HOME/.claude/agents"
PLUGINS_JSON="$HOME/.claude/plugins/installed_plugins.json"

mkdir -p "$SKILLS_DIR" "$AGENTS_DIR"

plugin_skills="$(python3 - "$PLUGINS_JSON" <<'PY'
import json, pathlib, sys

path = pathlib.Path(sys.argv[1])
if not path.is_file():
    sys.exit(0)
names = set()
for entries in json.loads(path.read_text()).get("plugins", {}).values():
    for entry in entries:
        manifest = pathlib.Path(entry["installPath"]) / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            continue
        for skill in json.loads(manifest.read_text()).get("skills", []):
            if isinstance(skill, str):
                names.add(pathlib.PurePosixPath(skill).name)
print("\n".join(sorted(names)))
PY
)"

for f in "$REPO"/*/SKILL.md; do
  dir="$(dirname "$f")"
  name="$(basename "$dir")"
  link="$SKILLS_DIR/$name"
  if grep -qx "$name" <<<"$plugin_skills"; then
    if [ -L "$link" ] && [ "$(readlink "$link")" = "$dir" ]; then
      rm "$link"
      echo "Removed $name: a plugin provides it."
    else
      echo "Skipped $name: a plugin provides it."
    fi
    continue
  fi
  ln -sfn "$dir" "$link"
done

for f in "$REPO"/*/agents/*.md; do
  [ -e "$f" ] && ln -sfn "$f" "$AGENTS_DIR/$(basename "$f")"
done
echo "Done."
