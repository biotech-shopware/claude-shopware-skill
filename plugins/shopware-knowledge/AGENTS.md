# Shopware Knowledge Maintenance

## Ownership

- `skills/shopware-development/`: runtime-neutral, self-contained instructions and examples. Keep platform invocation and installation outside it.
- `docs/maintenance/`: source verification, correction rationale and eval results. `docs/maintenance/README.md` lists which files are a frozen record of the 0.10.0 preparation. Not installed with the skill.
- `eval/`: fixed defect cases and valid controls, with a scored runner for Claude Code and a manual runner for Codex. See `eval/README.md`.

Preserve business invariants. Before changing a rule, record the failure it addresses, matching source evidence, and regression case. Do not add private project details, feedback provenance, personal paths, or unsupported universal thresholds.

## Checks

From the repository root:

```bash
python3 -m unittest discover -s plugin-tests/shopware-knowledge -p 'test_*.py'
python3 scripts/validate_skill_pack.py
claude plugin validate plugins/shopware-knowledge --strict
```

The validator checks structure only: links and heading anchors, that every reference can be reached from `SKILL.md`, the description budget, the bundled license and private-path hygiene. It does not test model behavior or whether a rule matches Shopware source. For behavior, run the scored cases in `eval/`. For facts, check the statement against the installed source or a matching stable core tag and record it in `docs/maintenance/source-verification.md`.

## Review Cadence

Once per month and before a release, review supported Shopware patch notes and stable source changes, relevant PHPStan rules, installed Symfony/PHP compatibility, and reported skill failures. Record inspected versions, decisions, and executed tests in the changelog/validation report. The cadence is a maintenance commitment, not a background automation.

Ship `0.10.0` only after review. Keep Claude/Codex manifests, skill version, and plugin changelog synchronized using the host version-bump script. Do not publish a tag as part of the preparation branch.
