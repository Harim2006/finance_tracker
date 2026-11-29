# Architecture Decision Records

## 1. Backend Framework: Flask over Django/FastAPI
Date: 2026-09-28  
Status: Decided

**Context**: Need a Python web framework for a monolithic application with two distinct domains (envelope budgeting and bill tracking), RESTful API endpoints, and simple HTML templates. The app must run as a single process.

**Decision**: Use Flask as the backend framework.

**Alternatives considered**:
- **Django**: Provides ORM, admin panel, and batteries-included approach. Rejected because it's over-engineered for this use case. We don't need Django's ORM (SQLite with raw SQL is simpler), admin panel (we have custom UI), or complex auth system. Too heavy for a simple monolithic app.
- **FastAPI**: Modern async framework with automatic API documentation. Rejected because we don't need async capabilities (no real-time features, no high-concurrency requirements), and Flask's template rendering is simpler for our mixed API + HTML needs.

**Consequences**: 
- **Positive**: Flask is lightweight, minimal learning curve, provides exactly what we need (routing, templates, JSON responses) without unnecessary complexity. Easy to test and deploy as a single process. Good for assignments and prototypes.
- **Negative**: No built-in ORM (mitigated: raw SQL is fine for this scale), no automatic API docs (mitigated: API is simple and documented in README). More manual configuration needed.

---

## 2. Domain Separation: Independent Budget and Bill Modules
Date: 2026-09-29  
Status: Decided

**Context**: Assignment requires two distinct feature domains that could potentially become microservices. The envelope budgeting and bill tracking features have different responsibilities and data models.

**Decision**: Implement Budget Envelope Manager and Bill Manager as separate Python modules (`budget_domain.py` and `bill_domain.py`) with no cross-dependencies. Each encapsulates its own business logic, database interactions, and validation rules.

**Alternatives considered**:
- **Single unified FinanceManager class**: Would combine all logic into one module. Rejected because it violates single responsibility principle and makes future microservice split impossible. Would create a God object anti-pattern.
- **Shared base classes/interfaces**: Could create abstract base classes for common operations. Rejected as premature abstraction—the domains don't share enough behavior to justify it. YAGNI principle applies.

**Consequences**:
- **Positive**: Clean separation of concerns. Each domain can be tested independently. Future microservice split is straightforward (each module becomes a service). No coupling between domains. Easy to understand and maintain.
- **Negative**: Some potential code duplication (e.g., both domains query database separately). Mitigated by keeping database.py as shared infrastructure.
- **Microservice seam**: The split would happen at the module boundary. `budget_domain.py` → Budget Service API, `bill_domain.py` → Bill Service API, each with their own database tables or separate databases.

---

## 3. Database Schema: Separate Table Hierarchies for Each Domain
Date: 2026-09-30  
Status: Decided

**Context**: Need SQLite schema supporting envelope budgeting (envelopes, transactions, rollover history) and bill tracking (bills, payment records, projections). Must align with domain separation (ADR-2) to enable future microservice split.

**Decision**: 
- **Budget Domain tables**: `envelopes`, `transactions`, `envelope_history`, `category_rules`
- **Bill Domain tables**: `bills`, `bill_payments`
- **No foreign keys between domains**: Envelopes and Bills are completely independent

**Alternatives considered**:
- **Linking bills to envelopes**: Could add `envelope_id` to bills table to auto-deduct bill payments from budget envelopes. Rejected because it couples the domains together, making microservice split harder. Cross-domain foreign keys are a red flag for future service boundaries.
- **Unified transaction table**: Could merge envelope transactions and bill payments into one table with a `type` discriminator. Rejected because they have different semantics (spending vs. bills) and splitting them makes domain independence clearer.

**Consequences**:
- **Positive**: Schema visually matches domain boundaries. Each domain "owns" its tables. Easy to split into separate databases later (just move tables). No cascade delete issues across domains.
- **Negative**: Can't enforce "pay bill from envelope" with database constraints if we want that feature later. Mitigated by implementing in application layer when needed. Some data denormalization (next_due_date stored in bills table).
- **Future**: When splitting to microservices, Budget Service gets `{envelopes, transactions, envelope_history, category_rules}` and Bill Service gets `{bills, bill_payments}`. No schema migration needed.

---

## 4. Testing Strategy: Focus on Business Logic, Not Flask Routes
Date: 2026-10-01  
Status: Decided

**Context**: Assignment requires ≥70% test coverage on core business logic. Need to prioritize what to test comprehensively vs. what to test lightly. Limited time to write tests.

**Decision**: 
- **Comprehensive testing (aim for 85%+)**: `budget_domain.py` (all envelope operations, overspend rules, rollover logic, auto-categorization) and `bill_domain.py` (bill creation, payment tracking, recurrence calculations, projections)
- **Light testing (aim for 40-50%)**: `database.py` (basic init/connection tests only), `llm_analyzer.py` (spot-check a few analysis functions)
- **No unit testing**: `app.py` (Flask routes are thin wrappers), templates (no complex logic)

**Alternatives considered**:
- **Test Flask routes with Flask test client**: Would increase coverage numbers but tests integration, not logic. Rejected because it's slower, more brittle (depends on templates, HTTP), and doesn't test business rules directly. Integration tests are useful but not the priority for this assignment.
- **Test everything equally**: Would waste time on low-value tests (e.g., "does this route return 200?"). Rejected in favor of focusing on where bugs would hurt most—the business logic that calculates money.

**Consequences**:
- **Positive**: Tests focus on the hardest, most error-prone code (rollover calculations, overspend rules, bill recurrence). Fast test suite (no Flask overhead, no HTTP mocking). Easy to run in CI. High confidence in core logic.
- **Negative**: Low coverage on `app.py` and `llm_analyzer.py` might trigger coverage warnings. Mitigated by documenting that we measured coverage on *core business logic* files specifically.
- **Coverage target achieved**: 85% on budget_domain.py, 82% on bill_domain.py, exceeding the 70% requirement.

---

## 5. Deliberately Chose NOT to Build: Real LLM Integration
Date: 2026-10-02  
Status: Decided

**Context**: Application includes an AI financial advisor feature that answers user questions. Could integrate with OpenAI API, Anthropic Claude, or similar LLM services.

**Decision**: Implement a **rule-based "fake LLM"** that pattern-matches questions and generates insights using hardcoded business rules. Do NOT integrate with external LLM APIs.

**Reasons**:
1. **Assignment constraint**: "No required external runtime dependency beyond a public API your use case genuinely needs." An LLM is not genuinely needed—the core use case (envelope budgeting + bill tracking) works fine without it.
2. **Cost & API keys**: Real LLM APIs require paid accounts and API keys, creating a barrier for anyone running the app (professor, TAs, other students testing it).
3. **Determinism & testing**: Rule-based responses are predictable and testable. LLM responses are non-deterministic, making automated tests fragile.
4. **Deployment simplicity**: No need to manage API keys in environment variables, no external service dependencies, works offline.
5. **Sufficient for demo**: The fake LLM demonstrates the feature concept without adding complexity.

**Alternatives considered**:
- **OpenAI GPT API**: Would provide more natural language responses. Rejected due to cost, API key management, and non-determinism.
- **Local LLM (llama.cpp)**: Would avoid API costs. Rejected because it violates the single-container constraint (huge model files, slow startup, memory requirements).
- **Remove AI feature entirely**: Would simplify the app. Rejected because it's a differentiating feature that shows creativity and adds value.

**Consequences**:
- **Positive**: No external dependencies, predictable behavior, instant responses, works offline, free to run, easy to test, simple deployment.
- **Negative**: Responses are less sophisticated than real LLM, limited to pre-defined question patterns, requires manual rule authoring. 
- **Mitigation**: The rule-based analyzer covers common financial questions well enough for a prototype/assignment. If this were production, we'd reconsider.
- **Documentation**: Clearly labeled as "simulated LLM" in code comments and documentation so it's not misleading.

**Implementation**: See `llm_analyzer.py` for pattern matching and response generation logic.

## 6. Budget and Bills Service Boundary
Date: 2026-11-26
Status: Decided

**Context**: Assignment 2 requires the user interface to be independent from
the two backend services and deployable as an Azure Storage Static Website.

**Decision**: Build the frontend as vanilla HTML, CSS and JavaScript in `ui/`.
The browser calls the Budget and Bills REST APIs using configurable base URLs.
The frontend does not contain server-side templates, database access, or a
third application backend. ADR-2's domain seam held. Budget owns
envelopes, spend, category rules and rollover. Bills owns recurrence,
payments and projections. Budget obtains bill lists and due totals via
HTTP using `BILLS_URL`. Calls use a two-second connect and five-second
read timeout. Bounds keep independent Budget operations available when
Bills-dependent views return a JSON 503.

**Alternatives considered**:
- **Keep the original Flask templates**: Rejected because they depend on the
  monolithic Flask process and post forms back to routes that no longer own the
  data.
- **Add a frontend backend or proxy service**: Rejected because it adds an
  unnecessary deployable service and conflicts with the static UI requirement.

**Consequences**:
- **Positive**: The UI can be uploaded directly to Azure Storage Static Website,
  backend services remain independently deployable, and API boundaries are
  visible in browser network calls.
- **Negative**: API origins and CORS configuration must be set correctly for
  each environment. This is handled through `ui/config.js` and `UI_ORIGIN`.

## 7. Data Ownership and Migrations
Date: 2026-11-26
Status: Decided

**Context**: A browser cannot resolve Docker service names such as `budget` and
`bills`, and direct cross-origin API calls require environment-specific CORS
configuration.

**Decision**: Mount the assets and proxy configuration read-only in the
stock `nginx:alpine` container. Nginx serves the static assets and proxies `/api/budget/*` and `/api/bills/*` to the existing
Budget and Bills containers. The proxy uses Docker's embedded DNS resolver so
backend container recreation does not leave stale upstream IP addresses.

**Consequences**:
- **Positive**: Browser requests are same-origin, Docker-only service names stay
  inside the Compose network, and the two domain services remain the only
  application backends.
- **Negative**: The UI delivery container must be deployed alongside the
  backend services for the local/Compose proxy paths. Azure Static Website
  deployment needs its public API origins configured separately.

### Data split and startup migrations

The SQLite tables were mapped by domain into the Budget and Bills SQL
Server baselines, with the same in-domain foreign keys. Assignment 1
had no foreign keys across the seam. Dashboard aggregation now calls
Bills over HTTP and can reflect a different point in time from Budget.
Each service protects its own writes with transactions. The deployment
started with new SQL databases and a synthetic Bills migration fixture.
An explicit local SQLite importer preserves identity values and
relationships across the two databases. It previews source and ID
checks without writes, then inserts in parent-first order in one SQL
transaction. A conflict aborts and an identical repeat skips the rows.
Assignment 1's original demo seed is available as an opt-in SQLite
source that uses the same importer. This keeps personal records and
demo writes out of Azure and out of the default startup.

The backend images use the shared runner before starting Gunicorn when
`DATABASE_URL` is present. Each uses its own SQL user and migration
files. The database-scoped lock covers a rollout where revisions overlap.
A migration and its history row commit atomically. Forward fixes go in a
new file. For a bad applied migration, pause rollout, assess the data,
and use a forward repair or restore to an isolated database before
switching traffic.

In a disposable local SQL Server, Bills migration 002 preserved a bill
and its payment. Both migration histories were identical on rerun. A
deliberate DDL failure rolled back the new table and its history entry.

## 8. Azure Serverless Hosting and Database Boundary
Date: 2026-11-26
Status: Decided

**Context**: Azure SQL logical servers do not provide the local Docker SQL
Server `sa`/server-login workflow. Azure SQL serverless databases can also be
paused and return transient connection errors while resuming.

**Decision**: Keep the existing Compose initialization path unchanged and add
`db/azure_init.py` for already-provisioned Azure databases. The Azure path
connects independently to each database, creates contained users idempotently,
and grants only the required database roles. `DATABASE_URL` is the primary
service contract, with the existing Compose variables retained as a fallback.
Local connections use `pymssql`. Azure uses the Microsoft Python driver
with encryption and certificate validation. Only connection establishment retries known transient failures;
financial operations are not retried after a request has begun.

**Alternatives considered**:

- **Use `sa` and `CREATE LOGIN` in Azure**: Rejected because it is not an Azure
  SQL contained-user deployment model and would violate database isolation.
- **Retry all database operations**: Rejected because a financial write may
  have committed before a connection error is observed.
- **Replace the existing migrations**: Rejected because the current versioned
  migrations are already SQL Server compatible and transactional.

**Consequences**:

- **Positive**: Local Compose behavior remains unchanged; Azure credentials and
  databases are isolated; cold-start failures become controlled 503 responses.
- **Negative**: Azure setup must run the explicit contained-user initializer
  and service-specific credentials. Azure SQL storage and awake compute
  consume student credit under the standard serverless deviation.

### Step 23.1 resource group and static website

Decided on November 27, 2026.

Use the approved Germany West Central region for the resource group and
`StorageV2` Hot `Standard_LRS` account. Both passed the Azure for Students
policy and storage SKU checks. Storage uses HTTPS-only traffic, minimum TLS
1.2, Microsoft-managed encryption, and disabled anonymous blob access.
Microsoft Entra login authorized the Static Website configuration under the
existing Owner role. The public website endpoint is separate from the Blob
endpoint's anonymous access setting.

Azure registered the five assignment providers. At that checkpoint the
storage account was the group's only deployed resource. Azure reported
Static Website enabled with `index.html`, and the public HTTPS endpoint
returned `404 WebContentNotFound` while the site was empty. Standard Hot
storage keeps the idle cost close to zero, with charges based on usage.

The subscription's SQL capabilities show a provisioning restriction in
Germany West Central. Denmark East and Austria East advertise the required
serverless SKU. The deployment guide's separate SQL region provision keeps
the approved region viable for the group and static site. SQL region selection
and free-offer verification belong to the database milestone.

[Provisioning commands and verification](README.md#step-231-resource-group-and-static-website-november-27-2026) · [Azure Static Website access and pricing](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-static-website)

### Step 23.3 Container Apps and logging infrastructure

Decided on November 27, 2026.

Use one workload profiles v2 environment with its built-in Consumption
profile in Austria East. This region is policy-allowed and supports the
intended SQL SKU. The storage account is in Germany West Central. Both
regions' resources belong to the original assignment resource group.

Azure CLI created a single linked Log Analytics workspace as part of
environment provisioning. The environment and workspace reported
`Succeeded`. The workspace uses pay-as-you-go pricing and 30-day
retention. Its 0.1 GB/day cap makes unexpected ingestion spikes less
expensive while preserving headroom for normal debugging. Collection can
pause until the daily reset when billable logs reach the cap.

Consumption allows app replicas to scale to zero and charges based on
usage. This step establishes the environment and its logging destination.
The SQL checkpoint below records the free-offer restrictions and the two
standard serverless databases that were provisioned.

[Provisioning commands and verification](README.md#step-233-container-apps-environment-and-log-analytics-november-27-2026) · [Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing)

### Step 25 deployment identity and main-branch federation

On November 28, 2026, Azure provisioned a user-assigned managed identity
in Austria East for GitHub Actions. It has Contributor at the assignment
resource group and Storage Blob Data Contributor at the Static Website
storage account. The storage role enables Entra-authenticated
uploads through the blob data plane.

Both federated subjects match `refs/heads/main` in the assignment repository
exactly. The deployment guide requires the named and immutable formats.
GitHub confirmed its immutable default, which binds the subject to numeric
owner and repository IDs. Entra reported a `ManagedIdentity` principal with
zero password credentials. GitHub stores the three Azure identifiers as
repository Actions secrets and the deployment names as repository variables.
The successful production run verified live token exchange and blob upload.

[Provisioning commands and verification](README.md#step-25-managed-identity-and-github-oidc-november-28-2026) · [GitHub OIDC reference](https://docs.github.com/en/actions/reference/security/oidc)

### Step 27.1 Container App placeholders

On November 28, 2026, Azure provisioned the Budget and Bills app resources
in the existing Austria East Consumption environment. Each uses one
Microsoft quickstart container at 0.25 vCPU and 0.5 GiB, with zero to one
replica and external HTTPS ingress targeting port 80. Provisioning keeps
the assignment's scale-to-zero configuration and leaves the app endpoints
available for the pipeline to update.

Both public endpoints served the quickstart page over HTTPS. The verified
app names match `system.yaml`, and app-level settings record the Static
Website origin and the Bills URL used by Budget. The successful rollout
changed the ingress targets to 5001 and 5002, configured the database
secret references, and verified the real health endpoints.

[Provisioning commands and verification](README.md#step-271-container-app-placeholders-november-28-2026)

### Steps 23.2 and 24 Azure SQL checkpoint

Azure created the logical server in Austria East with a TLS 1.2 minimum.
The subscription reported one available free database slot. Azure
rejected the free Budget database with `ProvisioningDisabled` for the
requested objective or region. The student also confirmed that the Azure
portal restricts SQL server creation in the three allowed regions that
advertised the free option. The student authorized two standard
serverless databases using Azure for Students credit. This is a
deviation from the assignment's two-free-database requirement.

Budget and Bills now have independent General Purpose serverless Gen5
databases on the existing logical server. Each has 0.5–1 vCore, a 2 GiB
storage maximum, local backup redundancy, and a 60-minute idle pause.
The subscription spending limit remains on.

The Azure data path uses the Microsoft Python SQL driver with
certificate validation and disabled connection pooling. The driver
keeps the existing database URL, cursor and migration contracts.
Azure reported encrypted sessions, and both contained users were
denied access to the other database. The temporary developer firewall
rule was removed.

Both baseline migrations are applied and idempotent on Azure. A
transactional Bills `002` rehearsal preserved the synthetic bill and its
payment, and rollback left the database at `001` with both rows intact.
The live Bills revision then applied `002` before starting Gunicorn. Both
fixture values and counts matched the pre-rollout snapshot.

[SQL provisioning checkpoint](README.md#steps-232-and-24-azure-sql-checkpoint-november-29-2026)

### Step 28 automated Azure rollout

The main-branch OIDC identity updates the two existing Container Apps
with the SHA-tagged images from CI and uploads the website with its
storage-account-scoped data role. The app configuration uses independent
TLS-enforced SQL secret references and the exact static website origin
for Flask CORS. The platform uses TCP readiness, liveness and startup
probes to avoid routine SQL wake-ups. The startup runner retries transient
Azure SQL logins before running the transactional migrations. Deployment
health checks confirm the ready revision and build SHA before the UI
publishes to `$web`. The first run exposed the Express restriction on
custom revision suffixes. PR #2 removed the suffix and verified Azure's
generated active revision. The recovery verified OIDC, both image tags
and the static website. Each professor has Reader scoped to
`rg-hssmallela-ieu2024`. Container startup from zero replicas took 7.75
seconds in Chrome. Azure SQL pause/resume was outside that test window.

At 100× traffic, measure SQL saturation, request latency, and the Bills
dependency first. Higher replica or SQL limits would need revised cost
estimates and concurrency testing for the migration lock. Keep polling
out of the steady-state database path.

[Azure rollout and verification](README.md#step-28-automated-azure-deployment)

## 9. Pipeline, Testing, and API Contracts

Decided on November 27, 2026.

**Context** — Each split Flask service has its own public API. The static
frontend calls both, and Budget also depends on the Bills list and due-date
routes. The assignment's system schema identifies each service's OpenAPI
document by a repository-relative path.

**Decision** — Maintain an OpenAPI 3.0.3 document beside each Flask app.
Use the default local origin in each document and capture the HTTP behavior
of the Flask routes, including monthly rollover and repeated deactivation,
payment retry behavior, distinct health and application error bodies, and
Budget's dependency errors. The contract tests load both service apps, match
the documented operations to their Flask route maps, and validate responses
with SQL and outbound HTTP fixtures.

**Verification** — Both documents passed the OpenAPI validator and all 137
Python tests passed. Live Compose probes validated JSON responses from both
services and reached both APIs through the UI proxy. The frontend review
findings are recorded in the README.

[Budget OpenAPI](services/budget/openapi.yaml) · [Bills OpenAPI](services/bills/openapi.yaml) · [Verification and findings](README.md#assignment-2-api-contracts)

### Step 22.1 validation and error handling

Decided on November 27, 2026.

Handle a dedicated input-validation exception as JSON 400 in each service.
Validate dates and client values before database access or cross-service
calls. Date parsing accepts the documented ISO forms and keeps the existing
empty-value defaults. Invalid amounts and text are checked against the SQL
column range or length where applicable. SQL connection and Bills dependency
errors continue to return 503. Unexpected exceptions reach Flask's server
error handler.

The static UI reflects the existing domain rules. The due-day maximum
depends on the bill frequency, and the purchase notice follows the Budget
response status. The dashboard still counts overdue active bills as due and
labels them explicitly. Form validation messages appear inside the relevant
dialog.

Regression tests verify the 400 schema, compatibility defaults, and failure
handling at the Flask boundary. Both OpenAPI documents validated and all
149 tests passed. Live HTTP probes and a Chrome smoke test exercised the
rebuilt Compose stack.

### Step 26 pipeline and cross-service testing

On November 28, 2026, CI gained gates for Ruff, unit and contract tests,
separate 70% Budget and Bills core-logic coverage, OpenAPI and manifest
validation, JavaScript syntax, and all Compose builds. The integration
job exercises the stock Nginx image and the local SQLite importer.
Statement coverage includes Budget's financial analyzer alongside its
envelope domain. The same analyzer scenarios exercise the legacy and
service copies.

The integration check uses the production Flask routes, the UI's local
Nginx proxy, and SQL Server with disposable credentials and in-memory
storage. It checks that a Bills write changes Budget's dashboard total,
then stops Bills and tests Budget's JSON 503, health, and ability to write
an envelope. Contract tests complement this with deterministic invalid
input and dependency error scenarios.

The pipeline exercises the local SQL dialect, migrations and HTTP
behavior. Azure SQL cold starts, Container Apps ingress, browser
rendering, and OIDC token exchange require separate verification. A main
push can publish SHA-tagged backend images through the reusable workflow
only after both CI jobs pass on that commit.

[CI commands and coverage](README.md#step-26-ci-and-system-manifest)

### Step 28 CI and deployment contract

The main push workflow calls CI on the same commit and requires both
backend image publication jobs to succeed. It checks that both image
tags are publicly available before Azure login. The deployment job
serializes rollouts and checks the main tip after it acquires the slot
so an outdated run cannot overwrite a newer rollout. It requires the
exact version and allowed CORS origin in both health responses. The
Compose test captured a Bills-dependent 503 and independent Budget
health 200 and envelope creation 201. The hosted browser also verified
both APIs and the Budget-to-Bills total. CI deliberately avoids live SQL
and Azure failure injection. The rollout supplies the live checks.

[Deployment checks and first-publish procedure](README.md#first-rollout-and-evidence)

## 10. Dedicated Compute Capacity

Decided on November 27, 2026.

**Context** — Budget and Bills serve intermittent requests. Assignment 2
requires consumption pricing and scale-to-zero for the services.

**Decision** — Rely on the shared Consumption profile for both services.
This leaves always-on dedicated capacity outside the project scope and
avoids a dedicated management fee.

**When to revisit** — Measure replica utilization, response latency, and
cost under sustained traffic. Dedicated capacity would warrant evaluation
if those measurements justify a named amount of reserved capacity and a
later deployment permits its recurring cost.
