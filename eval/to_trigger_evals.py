#!/usr/bin/env python3
"""Write short `claude plugin eval` cases that only record whether the skill is loaded.

Takes 12 prompts from should-trigger.md and 8 from should-not-trigger.md. Each case has
one `tool_used` grader and no files to review. Read the result per case: the skill
should be loaded for every `pos-*` case and for no `neg-*` case. Makes no model calls.
"""

from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
POSITIVE = [1, 6, 10, 15, 18, 20, 25, 31, 36, 37, 39, 45]
NEGATIVE = [1, 4, 6, 8, 12, 15, 16, 17]

GRADER = """---
type: tool_used
tool: Skill
input_match: '"skill"\\s*:\\s*"(?:[\\w-]+:)?shopware-development"'
arm: with-only
---
"""

PROMPT = """---
max_turns: 4
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill]
---

{prompt}
"""


def numbered_prompts(path):
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^(\d+)\.\s+(.*\S)\s*$", line)
        if match:
            found[int(match.group(1))] = match.group(2)
    return found


def write_cases(out):
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    written = []
    sources = (
        ("pos", POSITIVE, numbered_prompts(HERE / "should-trigger.md")),
        ("neg", NEGATIVE, numbered_prompts(HERE / "should-not-trigger.md")),
    )
    for kind, numbers, prompts in sources:
        for number in numbers:
            if number not in prompts:
                raise ValueError(f"no prompt {number} in the {kind} list")
            name = f"{kind}-{number:02d}"
            target = out / name
            (target / "graders").mkdir(parents=True)
            (target / "case.yaml").write_text(f'schema_version: "1.1"\nname: {name}\n', encoding="utf-8")
            (target / "prompt.md").write_text(PROMPT.format(prompt=prompts[number]), encoding="utf-8")
            (target / "graders" / "skill-fired.md").write_text(GRADER, encoding="utf-8")
            written.append(name)
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", help="directory to write the cases into (replaced if it exists)")
    args = parser.parse_args()
    try:
        written = write_cases(args.out)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"error: {exc}")
    print(f"wrote {len(written)} trigger case(s) to {args.out}")


if __name__ == "__main__":
    main()
