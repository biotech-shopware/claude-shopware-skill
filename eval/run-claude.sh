#!/usr/bin/env bash
# Score one version of the skill on the fixed cases with `claude plugin eval`.
#
#   eval/run-claude.sh <arm> <source> [claude plugin eval options]
#
# <arm>     label for the results folder, for example: current, new, old, none
# <source>  where the skill comes from:
#             a git ref     the skill as committed there (69ad424, HEAD, a tag)
#             a directory   a skill folder on disk that contains SKILL.md
#             worktree      the files in this checkout, committed or not
#             none          an empty plugin, to measure the model without the skill
#
# The script builds a throwaway plugin (that skill plus the generated cases)
# outside the repository, so nothing eval-related ships in the plugin.
# Reviews run with read-only tools. Every run is a model call billed to your
# account: pass --max-cost-usd. Needs Claude Code 2.1.269 or later.
#
# Examples:
#   eval/run-claude.sh new worktree --runs 2 --max-cost-usd 15
#   eval/run-claude.sh current 69ad424 --case c01 --runs 1 --max-cost-usd 2
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ARM="${1:?usage: eval/run-claude.sh <arm> <source> [options]}"
SRC="${2:?usage: eval/run-claude.sh <arm> <source> [options]}"
shift 2

WORK="$(mktemp -d "${TMPDIR:-/tmp}/shopware-eval-${ARM}.XXXXXX")"
PLUGIN="$WORK/shopware-knowledge"
SKILL="$PLUGIN/skills/shopware-development"
mkdir -p "$PLUGIN/.claude-plugin"
printf '{"name":"shopware-knowledge","version":"0.0.0","description":"Eval build of arm %s"}\n' "$ARM" \
    > "$PLUGIN/.claude-plugin/plugin.json"

GENERATOR_ARGS=()
if [ "$SRC" = "none" ]; then
    GENERATOR_ARGS+=(--no-skill-indicator)
elif [ "$SRC" = "worktree" ]; then
    mkdir -p "$SKILL"
    cp -R "$ROOT/plugins/shopware-knowledge/skills/shopware-development/." "$SKILL/"
elif [ -f "$SRC/SKILL.md" ]; then
    mkdir -p "$SKILL"
    cp -R "$SRC/." "$SKILL/"
else
    entry="$(git -C "$ROOT" ls-tree -r --name-only "$SRC" | grep -E '(^|/)shopware-development/SKILL\.md$' | head -n 1 || true)"
    [ -n "$entry" ] || { echo "error: no shopware-development/SKILL.md at '$SRC'" >&2; exit 1; }
    dir="$(dirname "$entry")"
    mkdir -p "$WORK/extract" "$SKILL"
    git -C "$ROOT" archive "$SRC" "$dir" | tar -x -C "$WORK/extract"
    cp -R "$WORK/extract/$dir/." "$SKILL/"
    rm -rf "$WORK/extract"
fi

# The ${array[@]+...} form keeps an empty array working under `set -u` on bash 3.2 (macOS).
python3 "$ROOT/eval/to_plugin_evals.py" "$PLUGIN/evals" ${GENERATOR_ARGS[@]+"${GENERATOR_ARGS[@]}"}

RESULTS="$ROOT/eval/results/${ARM}-$(date +%Y%m%dT%H%M%S)"
mkdir -p "$RESULTS"
echo "plugin under test: $PLUGIN"
echo "results:           $RESULTS"

status=0
claude plugin eval "$PLUGIN" \
    --scaffold --trust-plugin --no-publish \
    --ablation none --judge-model sonnet \
    --output-dir "$RESULTS" --json "$RESULTS/run.json" \
    "$@" || status=$?

rm -rf "$WORK"
exit "$status"
