# Search and Indexing

Contents: [Search Rules](#search-rules), [Mapping and Fetch Symmetry](#mapping-and-fetch-symmetry), [Entity Indexer Lifecycle](#entity-indexer-lifecycle), [Reindexing and Worker Discipline](#reindexing-and-worker-discipline), [Query Builder Customization](#query-builder-customization), [Reindexing and Operations](#reindexing-and-operations), [Review Prompts](#review-prompts), [Targeted Reindexing](#targeted-reindexing), [Elasticsearch Env Vars](#elasticsearch-env-vars), [Queue Statistics With Frosh Tools](#queue-statistics-with-frosh-tools)

## Search Rules

- Prefer Shopware's search and listing routes when the task is storefront search or filtering behavior.
- Use DAL reads for bounded backoffice or support tasks, not as a substitute for storefront search architecture.
- Treat Elasticsearch or OpenSearch extension points as mapping plus fetch plus query responsibilities together. Do not modify only one side.
- For existing entities, prefer subscribing to existing write events when that solves the requirement. Add a custom indexer only when the data really needs indexed batch rebuild behavior.

Example patterns:

```php
// Bad: raw DAL search used as a storefront search system
$criteria = new Criteria();
$criteria->addFilter(new ContainsFilter('name', $term));

return $this->productRepository->search($criteria, $context);
```

```php
// Preferred: use Shopware search or listing routes so the configured search backend stays authoritative
// The route discards the criteria limit. Page size is the request `limit` (since 6.7.3), else core.listing.productsPerPage
return $this->productSearchRoute->load(
    new Request(['search' => $term, 'limit' => 24]),
    $salesChannelContext,
    new Criteria()
)->getListingResult();
```

## Mapping and Fetch Symmetry

- If you extend indexed fields, update mapping and fetch behavior together.
- Keep mapped fields bounded and purpose-driven. Do not stuff large blobs or low-value debug data into the index.
- Preserve language, sales-channel, and visibility semantics when extending indexed data.
- When decorating existing indexers or Elasticsearch definitions, keep the change additive and compatible with the decorated service.

The contract on `AbstractElasticsearchDefinition` is `getMapping(Context $context): array` — there is no `mapping()` method; that name belongs to admin search indexers (`AbstractAdminIndexer`). An extra `mapping()` on a definition decorator is never called, and the field silently never reaches the index.

```php
// Preferred: extend mapping and fetch together through decoration
public function getMapping(Context $context): array
{
    $mapping = $this->inner->getMapping($context);
    $mapping['properties']['myField'] = AbstractElasticsearchDefinition::KEYWORD_FIELD;

    return $mapping;
}
```

Pair it with `fetch(array $ids, Context $context): array` so the indexed field is actually populated. The abstract `buildTermQuery()` returns `BoolQuery` in 6.6 and `BuilderInterface` in 6.7; declaring `BuilderInterface` in a decorator is a fatal error on 6.6.

## Entity Indexer Lifecycle

- Register custom indexers with the `shopware.entity_indexer` tag.
- `iterate()` owns full rebuild chunking. Keep it bounded with `IteratorFactory` so `bin/console dal:refresh:index` can process large data sets safely.
- `update()` should emit `EntityIndexingMessage` only for the changed IDs that actually need recomputation.
- `handle()` applies each batch synchronously or through a worker, depending on dispatch/context. Re-read current state there instead of trusting stale serialized entities.
- Implement the complete `EntityIndexer` contract for 6.6 and 6.7: `getName()`, `iterate()`, `update()`, `handle()`, `getTotal()`, and `getDecorated()`.
- If an indexer write would re-trigger indexing, use direct DBAL writes inside `handle()` or add the `EntityIndexerRegistry::DISABLE_INDEXING` state deliberately before writing through DAL. The state suppresses every indexer for that write, not only your own.
- If an indexer change implies a full rebuild, name that in rollout guidance and QA notes.

Example patterns:

```php
final class ExampleIndexer extends EntityIndexer
{
    public function __construct(
        private readonly IteratorFactory $iteratorFactory,
        private readonly EntityRepository $repository,
        private readonly ExampleIndexUpdater $updater
    ) {
    }

    public function getName(): string
    {
        return 'my_plugin.example.indexer';
    }

    public function iterate(?array $offset): ?EntityIndexingMessage
    {
        $iterator = $this->iteratorFactory->createIterator($this->repository->getDefinition(), $offset);
        $ids = $iterator->fetch();

        if ($ids === []) {
            return null;
        }

        return new EntityIndexingMessage(array_values($ids), $iterator->getOffset());
    }

    public function update(EntityWrittenContainerEvent $event): ?EntityIndexingMessage
    {
        $ids = $event->getPrimaryKeys(CustomerDefinition::ENTITY_NAME);
        if ($ids === []) {
            return null;
        }

        return new EntityIndexingMessage(array_values($ids), null, $event->getContext());
    }

    public function handle(EntityIndexingMessage $message): void
    {
        $ids = $message->getData();
        if (!\is_array($ids)) {
            return;
        }

        $ids = array_values(array_unique(array_filter($ids)));
        if ($ids === []) {
            return;
        }

        $this->updater->update($ids, $message->getContext());
    }

    public function getTotal(): int
    {
        return $this->iteratorFactory->createIterator($this->repository->getDefinition())->fetchCount();
    }

    public function getDecorated(): EntityIndexer
    {
        throw new DecorationPatternException(static::class);
    }
}
```

```php
// services.php
$services->set(ExampleIndexer::class)
    ->args([
        service(IteratorFactory::class),
        service('customer.repository'),
        service(ExampleIndexUpdater::class),
    ])
    ->tag('shopware.entity_indexer');
```

## Reindexing and Worker Discipline

- `bin/console dal:refresh:index` is the full-rebuild path. Treat it as an operational event, not a casual side effect of deployment.
- Keep indexer messages small. Store IDs and minimal context only.
- If indexing work can pile up behind checkout-sensitive messages, split transports or worker consumption accordingly.
- Document fallback behavior when Elasticsearch or OpenSearch is stale, disabled, or rebuilding.

## Query Builder Customization

- Extend product search query builders or search decorators instead of bypassing the configured search backend with raw SQL.
- Keep custom scoring, term expansion, and boosted fields explicit and measurable.
- If the project must support fallback to MySQL, make the degraded behavior explicit and observable.

## Reindexing and Operations

- Mapping changes require a reindex strategy. Do not ship mapping changes without naming the reindex implication.
- Keep index updates and batch jobs bounded.
- If the project uses admin OpenSearch or search-specific flags, document the opt-in or fallback behavior in release notes and QA guidance.
- When search behavior changes, verify both correctness and operational blast radius: index size, rebuild time, and fallback behavior.
- When a plugin writes data that a custom indexer depends on, verify the write event, message emission, worker consumption, and search result all line up end to end.

## Review Prompts

- Is storefront search using the correct route or backend abstraction?
- If a field is added to the index, is fetch logic updated to populate it?
- Does the custom search logic preserve language, visibility, and sales-channel scope?
- What happens when Elasticsearch or OpenSearch is disabled or stale?
- Is any search change going to force reindexing, and is that captured in rollout guidance?

## Targeted Reindexing

Two routes look similar and behave very differently. Pick deliberately.

**`POST /api/_action/index`** (singular) accepts an `only` list and reindexes just those indexers. Returns `204 No Content`.

```bash
curl -X POST https://shop.example.com/api/_action/index \
    -H "Authorization: Bearer <admin-token>" \
    -H "Content-Type: application/json" \
    -d '{"only": ["category.indexer"]}'
```

**`POST /api/_action/indexing`** (with `-ing`) reads **no request body**. It calls `sendIndexingMessage([], $skips)`, and an empty list means *every registered indexer* except post-update indexers and those named in the `indexing-skip` header. Sending `{"only": [...]}` to this route does not narrow anything — it queues a **full site-wide reindex**, and returns `200` with `{}`, not `204`.

Do not use `/api/_action/indexing` for a targeted rebuild: it can create an unexpectedly large workload.

The CLI equivalent is explicit and safer. It runs synchronously in the process unless `--use-queue` is set:

```bash
bin/console dal:refresh:index --only=category.indexer
```

Source: `Framework/Api/Controller/CacheController.php` (`/api/_action/index`, reads `only`); `Framework/Api/Controller/IndexingController.php` (`/api/_action/indexing`, header-only); `EntityIndexerRegistry::sendIndexingMessage()` empty-array semantics.

## Elasticsearch Env Vars

Both of these already default to `"1"` in `elasticsearch.yaml`. Setting them changes nothing on a default install — check for an existing `.env` override before treating either as a hardening step:

- `SHOPWARE_ES_THROW_EXCEPTION` — default `1`. When `0`, ES failures are only logged (level `critical`) and searches fall back to MySQL, which can melt the primary under load.
- `SHOPWARE_ES_USE_LANGUAGE_ANALYZER` — default `1`, present from **6.7.6**, not available in 6.6.

Admin Elasticsearch is a separate setup and needs both of:

- `ADMIN_OPENSEARCH_URL` — the admin ES/OpenSearch host. Default is empty; since 6.7.11 an empty value falls back to `localhost:9200`, so set it explicitly when the host is elsewhere.
- `SHOPWARE_ADMIN_ES_ENABLED=1`

then `bin/console es:admin:index`.

`ENABLE_OPENSEARCH_FOR_ADMIN_API` is **not required** to turn admin ES on. It is an additional experimental feature flag (`default: false`) that routes supported Admin API entity searches through OpenSearch. It needs `SHOPWARE_ADMIN_ES_ENABLED=1` and changes the admin index mappings, so run `es:admin:index` after toggling it.

Source: `src/Elasticsearch/Resources/config/packages/elasticsearch.yaml`; `Framework/Resources/config/packages/feature.yaml`.

## Queue Statistics With Frosh Tools

If Frosh Tools is already installed, inspect its versioned diagnostics contract before relying on:

- `GET /api/_action/frosh-tools/queue/list` (via `FriendsOfShopware/FroshTools`).
- Validate counter semantics against the installed plugin and transport. Queue counts alone do not prove handler completion, alias switching, or representative search consistency.

Full observability tooling in `25-patching-and-dependency-tooling.md`.
