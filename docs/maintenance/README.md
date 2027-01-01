# Maintenance Records

## Current

- [source-verification.md](source-verification.md): statements in the references checked against Shopware core at a pinned tag, with every correction and its evidence.
- [eval-results-0.11.1.md](eval-results-0.11.1.md): scored runs of the fixed cases with and without the skill, on Opus 5.6, Sonnet 5.6 and Haiku 5.5, and whether each model loads the skill.
- [corrections.md](corrections.md): rationale for the corrections made while preparing 0.10.0.
- [retrieval-design.md](retrieval-design.md): notes for an optional retrieval layer. Nothing ships for it.

## Frozen record of the 0.10.0 preparation

These files describe how 0.10.0 was prepared for Shopware AI Coding Tools. They are kept for history and are not maintained. The scripts that produced them (`preservation.py`, `build_knowledge_index.py`, `verify_core_anchors.py`, `prepare_upstream.py`) and the generated `knowledge-index.json` were removed afterwards; git history has them.

- `preservation-baseline.json`, `preservation-decisions.json`, `preservation-ledger.md`: where each piece of the pre-0.10.0 text went. Bookkeeping only. It never verified a statement against Shopware source.
- `validation-method.md`, `validation-results.md`, `eval-backend-review.json`, `eval-ui-review.json`: the checks run at the time.
- `upstream-handoff.md`, `upstream-pull-request.md`, `pull-request.md`: the first upstream submission.
