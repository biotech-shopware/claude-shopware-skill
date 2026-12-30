# Shopware Knowledge

Version-aware Shopware 6.6/6.7 development and review guidance for Claude Code and Codex. Includes backend/DAL, classic storefront, administration, CMS, cart/checkout, payments, recurring commerce, caching, queues, indexing, translations, accessibility, and tests.

## Installation

Use the marketplace or portable-skill instructions in the [repository README](../../README.md). The plugin name is `shopware-knowledge`; the skill name remains `shopware-development`.

```text
/plugin marketplace add biotech-shopware/claude-shopware-skill#dev
/plugin install shopware-knowledge@biotech-shopware-skills
```

Claude Code: `/shopware-knowledge:shopware-development <task>` (or the unqualified skill name when unique). Codex: `$shopware-development <task>`. Natural-language Shopware requests can also discover the skill.

No MCP server, hook, executable service, extra credentials, or other plugin is required. Runtime permissions and repository instructions still apply. Existing `test-writing`, `contributor-writing`, `shopware-documentation`, and `shopware-env` plugins retain their specialized workflow ownership.

## Scope

The entrypoint selects a mode and topic; examples live beside their owning rules. References do not cap reasoning or investigation. Version-sensitive behavior must be checked against installed source or a matching stable core tag.

- [Skill entrypoint](skills/shopware-development/SKILL.md)
- [Changelog](CHANGELOG.md)
- [Maintenance](AGENTS.md)
