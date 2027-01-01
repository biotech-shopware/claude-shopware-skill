# Changelog

## [0.11.2] - Unreleased

### Review Coverage

- Add a review step and an always-apply rule: check that every core class, interface, and constant the reviewed code uses still exists in the target version. A removed class fails only on the path that uses it (`new`, `throw new`, static call), and a `catch` or `instanceof` on it silently never matches. Example verified against v6.6.10.30 and v6.7.15.1: `InactiveCustomerException` is gone; core reports the case with `CustomerException::customerOptinNotCompleted()`.

## [0.11.1] - Unreleased

### Entrypoint and Navigation

- Open the description with the instruction to load the skill before reading or changing Shopware code, even for a small or read-only task. On four review cases Haiku 5.5 loaded the skill in 0 of 4 runs before this change and in 4 of 4 after it. Sonnet 5.6 still skips it on two cases that read as generic PHP (4 of 8 runs).

### Maintenance

- Correct two evaluation fixtures: clean control c12 used `AsyncPaymentHandlerInterface`, which does not exist in 6.6 (the interface is `AsynchronousPaymentHandlerInterface`), and clean control c13 had a package file with no autoload mapping.
- Tell each rule grader what is true about the reviewed code. A judge that sees only the review could not tell a real finding from an invented one and failed correct reviews.

## [0.11.0] - Unreleased

### Accuracy

- Check every reference statement by statement against Shopware v6.7.15.1 (v6.6.10.30 for 6.6 statements) and correct the 149 of 974 checkable statements that did not match the source, including code examples that failed or misbehaved as written. Evidence per statement is in `docs/maintenance/source-verification.md`.
- Add the caveats that prevent false review findings: core uses token-guarded GET routes on purpose, a login requirement is not an ownership check, and a route without `_acl` has no route-level privilege check.

### Entrypoint and Navigation

- Add an "Always Apply" block to `SKILL.md`: ten rules that hold in every mode, each linked to its reference, so they no longer depend on which topic is opened.
- Link every reference directly from `SKILL.md`; `messenger-handlers.md` becomes `29-messenger-handlers.md` and joins the queue row.
- Open every reference over 100 lines with a contents line.
- Extend the description with the terms people use when they ask (DAL, Store API, Flow Builder, custom fields, OpenSearch, Meteor, upgrade from 6.6).

### Maintenance

- Remove the knowledge index, the path-only anchor check, the preservation gate and the upstream export generator. Keep a small standard-library validator and add a scored runner for the 14 fixed cases (`eval/run-claude.sh`).

## [0.10.0] - Unreleased

### Packaging and Integration

- Package `shopware-knowledge` in the Shopware AI Coding Tools plugin layout, retaining the `shopware-development` skill trigger and all domain owners. Add Claude/Codex manifests, marketplace registration, portable export, and source/applicability metadata without a required MCP service.
- Integrate the local-development, missing-facts, and Administration/storefront contributions with their original commits. Preserve CMS guidance already present on `dev`.
- Remove tool pre-approvals and runtime-specific UI metadata. Let installed host plugins own their specialized workflows, with standalone fallbacks.
- Bundle the original MIT notice inside the installed skill so portable exports retain it; validate notice presence and export byte parity. Exclude generated Python bytecode from the upstream contribution.
- Add a dry-run-first upstream preparation adapter and narrow registration patch. Preserve one runtime corpus while adapting host metadata, documentation, namespaced validation and registry tests reproducibly.

### Instruction Quality

- Replace duplicate entrypoint descriptions and global execution rules with mode selection and direct relative topic links. Preserve one explicit constraint against limiting reasoning, investigation, or solution breadth.
- Keep detailed PR/QA and findings templates in task-specific references. Make review depth, runtime validation, report creation, and patch output follow the request and risk rather than a mandatory static-only three-pass format.
- Preserve enumeration, sibling comparison, source-of-record checks, prior-finding verification, DRY/KISS, coherent changes, and high-impact direction-choice discipline. Assign severity from evidence and impact, not missing-test counts or category labels.

### Technical Corrections

- Correct static cookie-helper use and consent lifecycle behavior; preserve scoped storefront initialization, repeated-component safety, semantic markup, and keyboard/focus requirements.
- Replace fixed cart-cache TTL/key/invalidation requirements with provider-specific freshness and authority contracts; keep deterministic recalculation and request deduplication.
- Clarify feature-flag-dependent HTTP cache variation, hash validation, response policy, and reverse-proxy rollout checks. Remove unsupported catalog-size thresholds and mandatory diagnostic-tool installation.
- Distinguish bounded ID reads from paginated discovery; preserve batch completeness. Clarify normal versus explicitly invoked destructive migrations and deployment/version triggers.
- Treat payment and renewal timeouts as unknown outcomes requiring reconciliation. Preserve server authority, ownership, signed callbacks, operation uniqueness, and financial-state consistency.
- Retain complete indexer contracts, targeted versus full reindex routes, transport-sensitive delay restrictions, complete test fixtures, CMS translations, and 6.6 compatibility boundaries.

### Verification and Maintenance

- Add a unit-level preservation ledger, fixed behavioral fixtures with clean controls, package/manifest checks, source anchors, and isolated installation/export checks. Executed results and remaining gaps are reported separately; fixture existence is not a claim of runtime validation.
- Document monthly source/framework/PHPStan review and a separate deterministic MCP retrieval design over the same corpus. No MCP runtime ships in this iteration.

Earlier release history remains in the [repository changelog](../../CHANGELOG.md).
