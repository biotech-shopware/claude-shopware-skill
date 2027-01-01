# Shopware Knowledge

Version-aware Shopware 6.6/6.7 development and review guidance for Claude Code and Codex. Includes backend/DAL, classic storefront, administration, CMS, cart/checkout, payments, recurring commerce, caching, queues, indexing, translations, accessibility, and tests.

## Installation

Use the marketplace or portable-skill instructions in the [repository README](../../README.md). The plugin name is `shopware-knowledge`; the skill name remains `shopware-development`.

```text
/plugin marketplace add biotech-shopware/claude-shopware-skill#dev
/plugin install shopware-knowledge@biotech-shopware-skills
```

Claude Code: `/shopware-knowledge:shopware-development <task>` (or the unqualified skill name when unique). Codex: `$shopware-development <task>`. Natural-language Shopware requests can also discover the skill.

Models do not always load the skill on their own. In our runs Opus 5.6 and Haiku 5.5 loaded it on nearly every Shopware task, while Sonnet 5.6 skipped it on tasks that read as generic PHP. To make it certain, invoke it by name, or add one line to the project's `CLAUDE.md` or `AGENTS.md`: "Use the shopware-development skill for all work in this repository."

No MCP server, hook, executable service, extra credentials, or other plugin is required. Runtime permissions and repository instructions still apply. Existing `test-writing`, `contributor-writing`, `shopware-documentation`, and `shopware-env` plugins retain their specialized workflow ownership.

## Scope

The entrypoint selects a mode and topic; examples live beside their owning rules. References do not cap reasoning or investigation. Version-sensitive behavior must be checked against installed source or a matching stable core tag.

- [Skill entrypoint](skills/shopware-development/SKILL.md)
- [Changelog](CHANGELOG.md)
- [Maintenance](AGENTS.md)
