#!/usr/bin/env python3
"""Structural checks for the shopware-development skill that no other tool runs.

Checks the entrypoint metadata, local links and heading anchors, that every
reference is linked directly from SKILL.md, that long references open with a
contents line, the bundled license and private-path hygiene. Standard library only. It does not test model behavior or whether a
rule matches Shopware source.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

PLUGIN = Path("plugins/shopware-knowledge")
SKILL = PLUGIN / "skills/shopware-development"
NAME = "shopware-development"
DESCRIPTION_BUDGET = 1024
CONTENTS_THRESHOLD = 100
MANIFESTS = (".claude-plugin/plugin.json", ".codex-plugin/plugin.json")


class Invalid(ValueError):
    pass


def frontmatter(text):
    """Read the flat `key: value` frontmatter this skill uses, including folded blocks."""
    match = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.S)
    if not match:
        raise Invalid("missing or unclosed frontmatter")
    data, key = {}, None
    for line in match[1].splitlines():
        if not line.strip():
            continue
        if line[0] in " \t":
            if key is None:
                raise Invalid("indented line before any key")
            data[key] = (data[key] + " " + line.strip()).strip()
            continue
        name, separator, value = line.partition(":")
        if not separator or not re.fullmatch(r"[A-Za-z][\w-]*", name):
            raise Invalid(f"unreadable frontmatter line: {line}")
        if name in data:
            raise Invalid(f"duplicate key: {name}")
        key, value = name, value.strip()
        data[key] = "" if re.fullmatch(r"[>|][+-]?", value) else value.strip("\"'")
    return data, text[match.end():]


def prose(text):
    """Exclude code examples from instruction and Markdown-link analysis."""
    lines = []
    fence = None
    for line in text.splitlines():
        marker = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = None
            continue
        if fence is None:
            lines.append(line)
    return "\n".join(lines)


def destinations(text):
    """Read inline and full/collapsed reference links, including balanced URLs.

    This intentionally is not a complete CommonMark parser. Code examples and
    inline code are ignored; backticked references/*.md paths are handled below.
    """
    text = re.sub(r"`+[^`\n]*`+", "", prose(text))
    definitions = {}
    for match in re.finditer(r"^\s{0,3}\[([^\]]+)\]:\s*(<[^>]+>|\S+)", text, re.M):
        definitions[match[1].strip().casefold()] = match[2].strip("<>")
    text = re.sub(r"^\s{0,3}\[[^\]]+\]:[^\n]*", "", text, flags=re.M)
    for match in re.finditer(r"!?\[([^\]\n]*)\](\(|\[)", text):
        pos = match.end()
        if match[2] == "[":
            end = text.find("]", pos)
            if end < 0:
                raise Invalid("unclosed reference link")
            label = (text[pos:end] or match[1]).strip().casefold()
            if label not in definitions:
                raise Invalid(f"undefined reference link: {label}")
            yield definitions[label]
            continue
        if pos < len(text) and text[pos] == "<":
            end = text.find(">", pos)
            if end < 0:
                raise Invalid("unclosed angle link")
            yield text[pos + 1:end]
            continue
        start, depth = pos, 0
        while pos < len(text):
            char = text[pos]
            if char == "\\":
                pos += 2
                continue
            if char == "(":
                depth += 1
            elif char == ")":
                if depth == 0:
                    break
                depth -= 1
            elif char.isspace() and depth == 0:
                break
            pos += 1
        if pos == len(text):
            raise Invalid("unclosed inline link")
        yield re.sub(r"\\([()])", r"\1", text[start:pos])
    # Bare reference paths are meaningful routing edges too, not behavior tests.
    yield from re.findall(r"`((?:\./|\.\./)*references/[\w./-]+\.md)`", prose(text))


def anchors(text):
    found, counts = set(), {}
    for line in prose(text).splitlines():
        match = re.match(r"^ {0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if not match:
            continue
        title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", match[1])
        title = re.sub(r"<[^>]+>", "", title).casefold()
        slug = re.sub(r"[^\w\- ]", "", title).replace(" ", "-")
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        found.add(f"{slug}-{count}" if count else slug)
    found.update(re.findall(r'''(?:id|name)=["']([^"']+)["']''', text))
    return found


class PackValidator:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.skill = (self.root / SKILL).resolve()
        self.plugin = (self.root / PLUGIN).resolve()
        self.errors = []

    def error(self, code, path, detail):
        try:
            path = Path(path).relative_to(self.root)
        except ValueError:
            pass
        self.errors.append(f"{code}: {path}: {detail}")

    def local(self, base, value, boundary):
        if not value.strip() or "\\" in value:
            raise Invalid("expected a nonempty POSIX relative path")
        parsed = urlsplit(value)
        if parsed.scheme or parsed.netloc or parsed.path.startswith(("/", "~")):
            raise Invalid("expected a relative bundled path")
        candidate = base / unquote(parsed.path)
        target = candidate.resolve()
        if not target.is_relative_to(boundary):
            raise Invalid(f"path escapes bundle: {value}")
        if not target.exists():
            raise Invalid(f"missing target: {value}")
        # A case-insensitive developer filesystem must not hide Linux CI errors.
        current = boundary
        for part in candidate.absolute().relative_to(boundary).parts:
            if part in (".", ".."):
                current = (current / part).resolve()
                continue
            if part not in {p.name for p in current.iterdir()}:
                raise Invalid(f"path case mismatch: {value}")
            current /= part
        return target

    def metadata(self):
        path = self.skill / "SKILL.md"
        try:
            data, body = frontmatter(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self.error("frontmatter", path, str(exc))
            return
        if data.get("name") != NAME:
            self.error("skill-name", path, f"expected {NAME}")
        description = data.get("description", "")
        if not description.strip() or len(description) > DESCRIPTION_BUDGET or re.search(r"<[^>]+>", description):
            self.error("description", path, f"requires 1..{DESCRIPTION_BUDGET} characters and no XML tags")
        if not body.strip():
            self.error("skill-body", path, "empty instructions")
        for manifest in MANIFESTS:
            manifest_path = self.plugin / manifest
            try:
                version = json.loads(manifest_path.read_text(encoding="utf-8")).get("version")
            except (OSError, ValueError) as exc:
                self.error("manifest", manifest_path, str(exc))
                continue
            if version != data.get("version"):
                self.error("version", manifest_path, f"manifest version {version} differs from SKILL.md {data.get('version')}")

    def license(self):
        path = self.skill / "LICENSE"
        try:
            blank = not path.read_text(encoding="utf-8").strip()
        except OSError:
            blank = True
        if blank:
            self.error("license-notice", path, "the bundled license notice is missing or blank")

    def runtime(self):
        skill = self.skill
        graph, texts = {}, {}
        for path in sorted(skill.rglob("*")):
            if path.is_symlink():
                self.error("symlink", path, "runtime bundle must contain regular files/directories")
            if path.suffix.lower() != ".md" or not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                self.error("runtime-text", path, str(exc))
                continue
            texts[path.resolve()] = text
            graph[path.resolve()] = set()
            # Hygiene lints deliberately do not assert behavior or match an answer.
            if re.search(r"(?:/Users/|/home/[^/\s]+/|/private/(?:tmp|var)/|[A-Za-z]:\\Users\\|file://|~/(?:Documents|Desktop)/)", text):
                self.error("private-path", path, "host/private path in runtime Markdown")
            if re.search(r"(?:slack\.com/(?:archives|messages)|slack://|slack\s+(?:thread|feedback|message|export|discussion)|feedback\s+(?:from|by)\s+@)", text, re.I):
                self.error("private-provenance", path, "private conversation provenance in runtime Markdown")
            if re.search(r"(?:with|using|via) the (?:Read|Glob|Grep|Task) tool|\bmcp__[\w_]+|\b(?:use|invoke|call)\s+(?:the\s+)?(?:TodoWrite|TaskCreate|AskUserQuestion)\b", prose(text), re.I):
                self.error("runtime-neutrality", path, "runtime-specific tool instruction; use capability-neutral wording")
        entry = skill / "SKILL.md"
        for path, text in texts.items():
            try:
                body = frontmatter(text)[1] if path == entry else text
                links = list(destinations(body))
            except Invalid as exc:
                self.error("markdown", path, str(exc))
                continue
            for link in links:
                parsed = urlsplit(link)
                if parsed.scheme in {"http", "https", "mailto", "tel"}:
                    continue
                try:
                    target = self.local(path.parent, link if parsed.path else path.name, skill)
                    if target in graph:
                        graph[path].add(target)
                    if parsed.fragment and target.suffix.lower() == ".md" and unquote(parsed.fragment) not in anchors(texts.get(target, "")):
                        raise Invalid(f"unknown heading fragment: {link}")
                except (Invalid, OSError, ValueError) as exc:
                    self.error("link", path, str(exc))
        reached, todo = set(), [entry]
        while todo:
            path = todo.pop()
            if path not in reached:
                reached.add(path)
                todo.extend(graph.get(path, ()))
        for path in graph:
            if path.is_relative_to(skill / "references") and path not in reached:
                self.error("unreachable-reference", path, "no route from SKILL.md")
        # Authoring rules: references sit one level below SKILL.md, and long ones open with a contents line.
        direct = graph.get(entry, set())
        for path, text in texts.items():
            if not path.is_relative_to(skill / "references"):
                continue
            if path in reached and path not in direct:
                self.error("not-linked-from-entry", path, "link every reference directly from SKILL.md")
            lines = text.splitlines()
            if len(lines) > CONTENTS_THRESHOLD and not any(line.startswith("Contents:") for line in lines[:12]):
                self.error("missing-contents", path, f"references over {CONTENTS_THRESHOLD} lines need a 'Contents:' line near the top")

    def run(self):
        self.metadata()
        self.license()
        self.runtime()
        return self.errors


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    errors = PackValidator(root).run()
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        raise SystemExit(1)
    print("skill pack OK")


if __name__ == "__main__":
    main()
