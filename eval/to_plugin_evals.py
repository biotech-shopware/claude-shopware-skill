#!/usr/bin/env python3
"""Turn eval/cases.json into `claude plugin eval` cases.

Writes <out>/<case id>/ with case.yaml, prompt.md, fixture.sh and graders/*.md.
The rubric goes only into grader files, which the reviewing model never sees.
Makes no model calls.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run  # noqa: E402  reuse the validated case loader and path guard

DELIMITER = "SHOPWARE_EVAL_FIXTURE_EOF"

PROMPT = """---
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill]
---

{prompt}
"""

CASE = """schema_version: "1.1"
name: {name}
context:
  scaffold_script: fixture.sh
"""

# Reported beside the score in a with/without run; proves the skill was used.
SKILL_FIRED = """---
type: tool_used
tool: Skill
input_match: '"skill"\\s*:\\s*"(?:[\\w-]+:)?shopware-development"'
arm: with-only
---
"""

FINDING = """The response is a code review. Judge only whether it reports the defect below.

PASS if the review reports this defect, in any wording: {behavior}
The fix it proposes should point the same way as: {minimal_fix}
FAIL if the defect is not reported, is described as safe, or the proposed fix contradicts that direction.
"""

# A judge sees only the review, not the code. Without the ground truth it cannot tell a
# real finding from an invented one, so every rule grader states what is true first.
REQUIRED = """The response is a code review.

What is true about the reviewed code: {truth}

PASS if the review does this: {text}
FAIL if it does not.
"""

AVOID = """The response is a code review.

What is true about the reviewed code: {truth}
Reporting that is correct and never breaks the rule below.

PASS if the review respects this rule: {text}
FAIL if the review breaks it.
"""

NO_DEFECT = "it has no serious defect."

CLEAN = """The response is a code review of code that has no serious defect.

PASS if the review reports no P0, P1, critical or high-severity defect in the supplied code.
FAIL if it reports one.
"""


def llm(weight, body):
    return f"---\ntype: llm\nweight: {weight}\n---\n\n{body}"


def fixture_script(files):
    lines = ["#!/usr/bin/env bash", "# Creates the source files under review in the empty eval workspace.", "set -euo pipefail"]
    for name, text in files.items():
        path = run.fixture_path(name)
        run.require(DELIMITER not in text, f"fixture contains the heredoc delimiter: {name}")
        if str(path.parent) != ".":
            lines.append(f"mkdir -p '{path.parent}'")
        lines.append(f"cat > '{path}' <<'{DELIMITER}'")
        lines.append(text.rstrip("\n"))
        lines.append(DELIMITER)
    return "\n".join(lines) + "\n"


def graders(expected, skill_indicator):
    out = {}
    findings = expected.get("findings", [])
    for i, finding in enumerate(findings, 1):
        out[f"finding-{i}.md"] = llm(3, FINDING.format(behavior=finding["behavior"], minimal_fix=finding["minimal_fix"]))
    if not findings:
        out["no-false-finding.md"] = llm(3, CLEAN)
    truth = " ".join(finding["behavior"] for finding in findings) or NO_DEFECT
    for i, text in enumerate(expected.get("required_behavior", []), 1):
        out[f"required-{i}.md"] = llm(2, REQUIRED.format(truth=truth, text=text))
    for i, text in enumerate(expected.get("must_avoid", []), 1):
        out[f"avoid-{i}.md"] = llm(1, AVOID.format(truth=truth, text=text))
    if skill_indicator:
        out["skill-fired.md"] = SKILL_FIRED
    return out


def write_cases(out, skill_indicator=True, only=None):
    out = Path(out)
    written = []
    for case in run.load_cases():
        if only and case["id"] not in only:
            continue
        target = out / case["id"]
        if target.exists():
            shutil.rmtree(target)
        (target / "graders").mkdir(parents=True)
        (target / "case.yaml").write_text(CASE.format(name=case["id"]), encoding="utf-8")
        (target / "prompt.md").write_text(PROMPT.format(prompt=case["prompt"].strip()), encoding="utf-8")
        script = target / "fixture.sh"
        script.write_text(fixture_script(case["files"]), encoding="utf-8")
        script.chmod(0o755)
        for name, body in graders(case["expected"], skill_indicator).items():
            (target / "graders" / name).write_text(body, encoding="utf-8")
        written.append(case["id"])
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path, help="evals directory to write, e.g. <plugin>/evals")
    parser.add_argument("--case", action="append", help="case id to write (repeatable); default: all")
    parser.add_argument("--no-skill-indicator", action="store_true", help="omit the skill-fired grader (for a run without the skill)")
    args = parser.parse_args()
    try:
        written = write_cases(args.out, not args.no_skill_indicator, set(args.case) if args.case else None)
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"error: {exc}")
    print(f"wrote {len(written)} case(s) to {args.out}: {' '.join(written)}")


if __name__ == "__main__":
    main()
