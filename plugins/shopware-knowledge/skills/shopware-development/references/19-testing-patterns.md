# Testing Patterns

Contents: [Test Scope](#test-scope), [Core Shopware Test Traits](#core-shopware-test-traits), [Fixtures and Builders](#fixtures-and-builders), [Repository Mocks](#repository-mocks), [Store API and Checkout Tests](#store-api-and-checkout-tests), [Migration and Wiring Tests](#migration-and-wiring-tests), [Coverage As A Review Finding](#coverage-as-a-review-finding), [Admin and Frontend Notes](#admin-and-frontend-notes)

## Test Scope

Pick the narrowest test that still proves the behavior:

- unit tests for pure services, mappers, validators, and retry logic
- integration tests for DAL definitions, decorators, migrations, and service wiring
- Store API or HTTP-level tests for customer-facing routes and checkout behavior
- command tests for Symfony console entry points

## Core Shopware Test Traits

- Use `IntegrationTestBehaviour` when the code needs the kernel, container, and DB transaction isolation.
- Use `SalesChannelApiTestBehaviour` when the behavior is best proven through Store API routes. Combine it with `IntegrationTestBehaviour`, which supplies the kernel, container, and rollback it lacks.
- Use `KernelTestBehaviour` for service or command tests that do not write to the database; it opens no transaction.
- Keep test bootstrap behavior aligned with Shopware's plugin test bootstrap patterns instead of ad hoc kernel boot code.

Example patterns:

```php
// Bad: plain PHPUnit test with manual kernel boot and no transaction rollback
final class ProductServiceTest extends TestCase
{
    protected function setUp(): void
    {
        $classLoader = require __DIR__ . '/../vendor/autoload.php';
        $this->kernel = KernelFactory::create('test', true, $classLoader);
        $this->kernel->boot();
    }
}
```

```php
// Preferred: Shopware integration trait with test-local fixture setup
final class ProductServiceTest extends TestCase
{
    use IntegrationTestBehaviour;
    use BasicTestDataBehaviour;

    public function testCreatesProduct(): void
    {
        $repository = $this->getContainer()->get('product.repository');
        $context = Context::createDefaultContext();
        $productId = Uuid::randomHex();

        $repository->create([[
            'id' => $productId,
            'productNumber' => 'P-' . $productId,
            'name' => 'Test product',
            'stock' => 1,
            'taxId' => $this->getValidTaxId(),
            'price' => [[
                'currencyId' => Defaults::CURRENCY,
                'gross' => 10.0,
                'net' => 8.4,
                'linked' => false,
            ]],
        ]], $context);

        static::assertSame($productId, $repository->searchIds(new Criteria([$productId]), $context)->firstId());
    }
}
```

## Fixtures and Builders

- Build only the data the test needs.
- Keep reusable product, customer, and order builders small and explicit.
- Avoid global shared fixtures that make tests order-dependent or hard to reason about.
- Use transaction rollback from the Shopware test traits instead of hand-written cleanup where possible. Rollback does not undo DDL, which MySQL commits implicitly: revert schema changes by hand in migration tests.

## Repository Mocks

- Prefer `StaticEntityRepository` or equivalent Shopware-friendly patterns for unit tests that need repository-like behavior without full DAL integration.
- Do not mock DAL internals so deeply that the test only proves the mock arrangement.
- Queue the actual result type expected by each repository call: an entity collection or `EntitySearchResult` for `search()`, an `IdSearchResult` or ID array for `searchIds()`, or a callable when the result depends on `Criteria`. Keep queued results in call order.

```php
// Preferred: static repository in a unit test boundary
$customer = (new CustomerEntity())->assign([
    'id' => $customerId,
    'email' => 'test@example.com',
]);

$repository = new StaticEntityRepository([
    new CustomerCollection([$customer]),
]);
```

## Store API and Checkout Tests

- Use `SalesChannelApiTestBehaviour` or request-level tests for custom Store API routes, cart mutations, and checkout behavior.
- For cart or checkout changes, verify both success and rejection paths.
- If pricing, tax, shipping, or payment method selection changes, prove the behavior through a sales-channel-aware test instead of only testing one service in isolation.

## Migration and Wiring Tests

- Integration-test destructive schema assumptions, backfill orchestration, and new indexes when the migration risk is real.
- After adding decorators, handlers, or scheduled tasks, run at least one boot-path or container-compilation check.
- If a migration changes entity structure, add one integration test that proves the repository shape still works after boot.

## Coverage As A Review Finding

When a diff touches any of these, state which of them have regression tests:

- queue handlers and message consumers
- writes to external systems
- price, tax, or shipping resolution
- ownership and ACL checks
- migrations and schema changes
- plugin `update()` / `postUpdate()` hooks, which `plugin:update:all` skips without a pending upgrade version (see `26-plugin-lifecycle-and-activation.md`)

Report the identifiable unprotected failure mode and the missing regression check. Test count alone does not establish a defect or P1 severity; separate coverage observations and unexecuted runtime checks from confirmed code failures.

Name what is untested rather than the count: "the renewal handler and the tax-exemption path have no coverage" is actionable; "coverage is low" is not.

## Admin and Frontend Notes

- Keep admin E2E coverage targeted. Use it when build/runtime behavior matters more than isolated service logic.
- For storefront-heavy work, use smoke checks and targeted browser verification where performance or accessibility risk is real, but keep the primary ownership of browser-accessibility rules in `17-accessibility-and-template-best-practices.md`.
