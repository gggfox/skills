#!/usr/bin/env python3
"""Check the skill files of this repo.

Usage: python3 tools/check-skills.py [--root DIR]

The script needs Python 3 and no other package. It exits 0 when all checks
pass and 1 when one check fails. Each failure is one line: file:line: message,
or file: message when no line applies.

Checks:
1. Each skill folder has a SKILL.md. Its frontmatter parses, `name:` equals
   the folder name and `description:` is not empty.
2. Each script path and each relative link in a Markdown file resolves.
3. The skill counts in README.md match the folders.
4. Each relative import in the .mjs and .py scripts resolves.

Paths in the skill text are plugin-relative: `skills/<name>/...`. This repo
holds the skill folders at its root, so `skills/` is dropped when a path is
resolved. A `scripts/...` path is relative to the skill folder.
"""
import argparse
import ast
import pathlib
import re
import sys

NOT_SKILLS = {"licenses", "tools"}
PRUNE = {".git", ".claude", ".github", "node_modules"}

SAMPLE_PATHS = {
    ("potato-show-me-your-work/SKILL.md", "scripts/snapshot.sh"): "sample log row of the checked project",
    ("wizard/SKILL.md", "scripts/"): "folder of the user's project, not of this skill",
    ("potato-poteto-mode/agents/poteto-agent.md", "skills/poteto-mode/SKILL.md"):
        "end of a path searched in the plugin cache of the source repo, where the skill has no potato- prefix",
}

PLUGIN_ROOT = re.compile(r"(?:<plugin>|\$\{?\w*PLUGIN_ROOT\}?)$")
PRE = r"(?<![\w.~${}<>:-])(?P<pre>(?:(?:<[^<>/]+>|[\w.~${}:-]+)/)*)"
SKILLS_REF = re.compile(PRE + r"skills/(?P<name>[\w.-]+)(?P<rest>(?:/[\w.-]+)*/?)")
SCRIPTS_REF = re.compile(PRE + r"(?P<path>scripts/(?:[\w.-]+(?:/[\w.-]+)*/?)?)")
PLACEHOLDER = re.compile(r"<[^>]+>|\$\{[^}]+\}")
LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)|^\s*\[[^\]]+\]:\s*<?(\S+?)>?\s*$")
FENCE = re.compile(r"^\s*(```+|~~~+)")
INLINE_CODE = re.compile(r"`[^`\n]*`")
MJS_IMPORT = re.compile(
    r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)(['"])(\.{1,2}/[^'"]*|\.{1,2})\1"""
)
FRONT_KEY = re.compile(r"^([A-Za-z][\w-]*):(?:\s+(.*))?$")


USED_SAMPLES = set()


class Report:
    def __init__(self):
        self.failures = []

    def fail(self, path, line, message):
        where = f"{path}:{line}" if line else str(path)
        self.failures.append(f"{where}: {message}")


def parse_frontmatter(text):
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return None, "the file does not start with a line of three dashes"
    fields = {}
    key = None
    for i, raw in enumerate(lines[1:], start=2):
        if raw.rstrip() == "---":
            return fields, None
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw[0] in " \t":
            if key is None:
                return None, f"line {i}: indented line before any key"
            fields[key] = (fields[key] + " " + raw.strip()).strip()
            continue
        m = FRONT_KEY.match(raw.rstrip())
        if not m:
            return None, f"line {i}: not a `key: value` line"
        key, value = m.group(1), (m.group(2) or "").strip()
        if value[:1] in ("'", '"'):
            quote = value[0]
            if len(value) < 2 or value[-1] != quote:
                return None, f"line {i}: the quoted value of `{key}` is not closed"
            value = value[1:-1]
        elif value in (">", "|", ">-", "|-"):
            value = ""
        fields[key] = value
    return None, "the frontmatter has no closing line of three dashes"


def check_frontmatter(root, skills, report):
    for name in skills:
        rel = f"{name}/SKILL.md"
        path = root / rel
        if not path.is_file():
            report.fail(f"{name}/", 0, "the skill folder has no SKILL.md")
            continue
        fields, error = parse_frontmatter(path.read_text(encoding="utf-8"))
        if error:
            report.fail(rel, 1, f"frontmatter does not parse: {error}")
            continue
        if fields.get("name") != name:
            report.fail(rel, 2, f"name is {fields.get('name')!r}, but the folder is {name!r}")
        if not fields.get("description"):
            report.fail(rel, 0, "description is missing or empty")


def markdown_files(root, skills):
    for name in skills:
        yield from sorted((root / name).rglob("*.md"))
    readme = root / "README.md"
    if readme.is_file():
        yield readme


def exists_in_repo(root, rel):
    return (root / rel).exists()


def check_script_paths(root, rel, line_no, line, skills, report):
    skill = rel.split("/")[0]
    for m in SKILLS_REF.finditer(line):
        pre = m.group("pre").rstrip("/")
        last = pre.rsplit("/", 1)[-1] if pre else ""
        if pre and not PLUGIN_ROOT.search(last):
            continue
        text = m.group(0)
        target = m.group("name") + m.group("rest")
        if (rel, text) in SAMPLE_PATHS:
            USED_SAMPLES.add((rel, text))
            continue
        if not exists_in_repo(root, target):
            report.fail(rel, line_no, f"path {text!r} does not resolve (looked for {target!r})")
    for m in SCRIPTS_REF.finditer(line):
        pre = m.group("pre").rstrip("/")
        if "skills/" in m.group("pre"):
            continue
        segments = pre.split("/") if pre else []
        if all(PLACEHOLDER.fullmatch(s) for s in segments):
            target = f"{skill}/{m.group('path')}"
        elif len(segments) == 1 and segments[0] in skills:
            target = f"{segments[0]}/{m.group('path')}"
        elif segments and all(s == ".." for s in segments):
            continue
        else:
            report.fail(rel, line_no, f"path {m.group(0)!r} has a prefix that the check does not know")
            continue
        text = m.group("pre") + m.group("path")
        entry = next((k for k in ((rel, m.group("path")), (rel, text)) if k in SAMPLE_PATHS), None)
        if entry:
            USED_SAMPLES.add(entry)
            continue
        if not exists_in_repo(root, target):
            report.fail(rel, line_no, f"path {text!r} does not resolve (looked for {target!r})")


def link_targets(lines):
    fence = None
    for i, raw in enumerate(lines, start=1):
        m = FENCE.match(raw)
        if m:
            marker = m.group(1)[0]
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            continue
        if fence:
            continue
        for lm in LINK.finditer(INLINE_CODE.sub("", raw)):
            yield i, lm.group(1) or lm.group(2)


def resolve_link(md_path, target):
    target = target.split("#", 1)[0].split("?", 1)[0]
    if not target or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target) or target.startswith("/"):
        return None
    return (md_path.parent / target).resolve()


def check_links(root, md_path, rel, lines, report):
    root = root.resolve()
    for line_no, target in link_targets(lines):
        resolved = resolve_link(md_path, target)
        if resolved is None:
            continue
        candidates = [resolved]
        parts = resolved.relative_to(root).parts if resolved.is_relative_to(root) else ()
        if "skills" in parts:
            candidates.append(root.joinpath(*parts[parts.index("skills") + 1:]))
        if not any(c.exists() for c in candidates):
            report.fail(rel, line_no, f"link {target!r} does not resolve")


def check_text(root, skills, report):
    for md_path in markdown_files(root, skills):
        rel = md_path.relative_to(root).as_posix()
        lines = md_path.read_text(encoding="utf-8").split("\n")
        for line_no, line in enumerate(lines, start=1):
            check_script_paths(root, rel, line_no, line, skills, report)
        check_links(root, md_path, rel, lines, report)


def check_readme_counts(root, skills, report):
    readme = root / "README.md"
    if not readme.is_file():
        report.fail("README.md", 0, "the file is missing")
        return
    text = readme.read_text(encoding="utf-8")
    pstack = [s for s in skills if s.startswith("potato-")]
    principles = [s for s in pstack if s.startswith("potato-principle-")]
    matt = [s for s in skills if not s.startswith("potato-") and s != "impeccable"]
    expected = {
        "Matt Pocock skills in the table": (r"\|\s*(\d+) skills, see \[Notes for the Matt Pocock", len(matt)),
        "pstack skills in the table": (r"\|\s*(\d+) skills, see \[Notes for the pstack", len(pstack)),
        "potato-principle-* skills": (r"The (\d+) `potato-principle-\*`", len(principles)),
    }
    for label, (pattern, actual) in expected.items():
        m = re.search(pattern, text)
        if not m:
            report.fail("README.md", 0, f"the check cannot find the count of {label}")
        elif int(m.group(1)) != actual:
            report.fail("README.md", text[: m.start()].count("\n") + 1,
                        f"README says {m.group(1)} for {label}, the folders hold {actual}")
    for name in principles:
        fields, _ = parse_frontmatter((root / name / "SKILL.md").read_text(encoding="utf-8")) if (root / name / "SKILL.md").is_file() else ({}, None)
        if fields and fields.get("user-invocable") != "false":
            report.fail(f"{name}/SKILL.md", 0, "a potato-principle-* skill must set `user-invocable: false`")
    bucket_rows = [
        line.strip().strip("|").split("|")[-1]
        for line in text.split("\n")
        if re.match(r"^\|\s*`(?:engineering|productivity|misc|in-progress)`\s*\|", line)
    ]
    listed = {n for row in bucket_rows for n in re.findall(r"`([^`]+)`", row)}
    if listed != set(matt):
        missing = sorted(set(matt) - listed)
        extra = sorted(listed - set(matt))
        report.fail("README.md", 0, f"bucket table differs from the folders: not listed {missing}, not a folder {extra}")


def check_imports(root, report):
    for path in sorted(root.rglob("*")):
        rel_parts = path.relative_to(root).parts
        if PRUNE & set(rel_parts) or path.suffix not in (".mjs", ".py") or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".mjs":
            for m in MJS_IMPORT.finditer(text):
                spec = m.group(2)
                if not (path.parent / spec).is_file():
                    report.fail(rel, text[: m.start()].count("\n") + 1, f"import {spec!r} does not resolve to a file")
        else:
            check_py_imports(path, rel, text, report)


def check_py_imports(path, rel, text, report):
    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        report.fail(rel, error.lineno or 0, f"the file does not parse: {error.msg}")
        return
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not node.level:
            continue
        base = path.parent
        for _ in range(node.level - 1):
            base = base.parent
        if node.module:
            if not module_exists(base, node.module):
                report.fail(rel, node.lineno, f"relative import of {'.' * node.level}{node.module} does not resolve")
        else:
            for alias in node.names:
                if not module_exists(base, alias.name):
                    report.fail(rel, node.lineno, f"relative import of {'.' * node.level}{alias.name} does not resolve")


def module_exists(base, dotted):
    target = base.joinpath(*dotted.split("."))
    return target.with_suffix(".py").is_file() or (target / "__init__.py").is_file()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent),
                        help="repo folder to check (default: the repo of this script)")
    root = pathlib.Path(parser.parse_args().root).resolve()
    skills = sorted(p.name for p in root.iterdir()
                    if p.is_dir() and not p.name.startswith(".") and p.name not in NOT_SKILLS)
    report = Report()
    check_frontmatter(root, skills, report)
    check_text(root, skills, report)
    check_readme_counts(root, skills, report)
    check_imports(root, report)
    for rel, text in sorted(set(SAMPLE_PATHS) - USED_SAMPLES):
        report.fail(rel, 0, f"allow-list entry {text!r} matches no path in the file: remove it")
    if report.failures:
        print("\n".join(report.failures))
        print(f"FAIL: {len(report.failures)} problem(s) in {len(skills)} skill folders")
        return 1
    print(f"OK: {len(skills)} skill folders, no problem found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
