
# Personal Finance Tracker

A Flask-based personal finance management application combining
envelope budgeting, recurring bill tracking and rule-based financial
analysis.

Assignment 1 shipped as a Flask/SQLite monolith. The deployed Assignment 2
system has independent Budget and Bills APIs, separate Azure SQL databases,
and a static frontend. The monolith instructions below describe Assignment 1.

**Live application** · [Static website](https://hssmallelaieu2024ui.z1.web.core.windows.net/) · [Deployment results](#verified-azure-deployment) · [Requirements audit](docs/assignment-2-audit.md) · [Architecture and schema diagrams](docs/assignment-2-diagrams.md)

## Features

### Domain A: Envelope Budgeting

- Create and manage budget envelopes.
- Set monthly budget allocations.
- Allocate funds and record spending transactions.
- Stop rule: prevents spending beyond the available balance.
- Borrow rule: permits negative balances.
- Monthly rollover with historical records.
- Protection against repeated rollover within the same month.
- Automatic transaction categorization based on merchant patterns.
- Input validation and appropriate HTTP error responses.

### Domain B: Bill and Subscription Tracking

- Create recurring bills and subscriptions.
- Track payment status and payment history.
- Automatically advance due dates after payment.
- Project upcoming bill occurrences.
- Deactivate recurring bills while preserving payment history.
- Validate amounts, frequencies and due dates.

### Additional Features

- Web-based financial dashboard.
- Simulated bank transaction API.
- Rule-based financial question answering and insights.
- Persistent SQLite storage.
- Automated database initialization and legacy data repairs.
- Automated unit, regression and integration tests.

## Technology Stack

- Python 3.11
- Flask 3.0
- SQLite
- HTML, CSS and vanilla JavaScript
- python-dateutil
- Python unittest
- coverage.py for development testing

## Installation

### Prerequisites

- Python 3.11
- pip
- Git

### Clone the repository

```bash
git clone https://github.com/Harim2006/finance_tracker.git
cd finance_tracker
```

### Create a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation scripts, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Start the application

```bash
python app.py
```

Open http://localhost:5000 in your browser.

The database is initialized automatically. Sample data is
created when the database is initially empty.

## Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| PORT | 5000 | HTTP listening port |
| DATA_DIR | ./data | SQLite database directory |

Example configuration in Windows PowerShell:

```powershell
$env:PORT = "8080"
$env:DATA_DIR = "./data"
python app.py
```

Example configuration in Linux/macOS:

```bash
PORT=8080 DATA_DIR=./data python app.py
```

The application binds to 0.0.0.0 and stores its database at
DATA_DIR/finance.db.

The data directory must be writable and persistent across
application restarts.

## Architecture

The application uses a modular monolithic architecture.

```mermaid
flowchart TD
    Client[Browser / API Client] --> App[Flask - app.py]
    App --> Budget[BudgetEnvelopeManager]
    App --> Bills[BillManager]
    App --> Analyzer[FinanceLLMAnalyzer]
    Budget --> Validation[validation.py]
    Bills --> Validation
    Budget --> Database[database.py]
    Bills --> Database
    Database --> SQLite[(SQLite)]
```

The two financial domains do not import each other directly.

Shared infrastructure handles database connections and
reusable validation.

## Database Design

```mermaid
erDiagram
    ENVELOPES ||--o{ TRANSACTIONS : contains
    ENVELOPES ||--o{ ENVELOPE_HISTORY : records
    ENVELOPES ||--o{ CATEGORY_RULES : categorizes
    BILLS ||--o{ BILL_PAYMENTS : contains
```

Budget domain tables:

- envelopes
- transactions
- envelope_history
- category_rules

Bill domain tables:

- bills
- bill_payments

No foreign keys connect the two financial domains.

## Assignment 1 API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | / | Dashboard |
| GET | /envelopes | List envelopes |
| POST | /envelopes/create | Create envelope |
| POST | /envelopes/{id}/allocate | Allocate funds |
| POST | /envelopes/{id}/spend | Record spending |
| POST | /envelopes/rollover | Execute monthly rollover |
| GET | /bills | List active bills |
| POST | /bills/create | Create recurring bill |
| POST | /bills/{id}/pay | Record payment |
| POST | /bills/{id}/deactivate | Deactivate bill |
| GET | /bills/upcoming?months=3 | Project bill occurrences |
| POST | /api/bank/transaction | Import simulated purchase |
| POST | /simulate-purchase | Simulate purchase |
| GET | /api/dashboard/summary | Dashboard statistics |
| GET | /analysis/insights | Financial insights |

The table lists the principal verified endpoints.

### HTTP Error Handling

- 400: Invalid or missing input.
- 404: Requested resource does not exist.
- 409: Conflicting operation, duplicate envelope or blocked overdraft.

## Running Tests

Install the test dependencies and run the complete automated suite.

```bash
python -m pip install -r requirements-test.txt
python -m unittest discover -v
```

Install the development coverage tool:

```bash
python -m pip install coverage
```

Measure application statement coverage:

```bash
python -m coverage erase
python -m coverage run --source=budget_domain,bill_domain,database,validation,app,llm_analyzer -m unittest discover -v
python -m coverage report -m
```

Generate an HTML coverage report:

```bash
python -m coverage html
```

Open htmlcov/index.html in a browser.

### Assignment 1 Verified Test Results

Corrective iteration: November 25, 2026.

- Total tests: 105
- Passed: 105
- Failures: 0
- Errors: 0
- Overall statement coverage: 93.38%

| Module | Statement Coverage |
|--------|-------------------|
| app.py | 86% |
| budget_domain.py | 98% |
| bill_domain.py | 88% |
| database.py | 96% |
| llm_analyzer.py | 100% |
| validation.py | 97% |

Tests use temporary databases to isolate test data from
the application's persistent financial records.

Statement coverage measures executed code and does not
guarantee that all possible edge cases have been tested.

## Project Structure

```text
finance_tracker/
├── app.py
├── budget_domain.py
├── bill_domain.py
├── database.py
├── validation.py
├── llm_analyzer.py
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── envelope.html
│   └── bills.html
├── test_app.py
├── test_budget_domain.py
├── test_bill_domain.py
├── test_database.py
├── test_llm_analyzer.py
├── requirements.txt
├── README.md
├── ADR.md
├── AI_USAGE.md
└── .gitignore
```

## Deployment Baseline

- Runs as a single application process.
- Binds to 0.0.0.0.
- Reads the listening port from PORT.
- Uses DATA_DIR for persistent storage.
- Initializes its SQLite schema automatically.
- Installs runtime dependencies from requirements.txt.
- Does not require an external database server.
- Does not require an external LLM API or API key.

The application currently uses the Flask development server.
Production server configuration, containerization and cloud
deployment are subsequent deployment tasks.

## Known Limitations

- Single-user application without authentication.
- Simulated bank integration rather than real banking services.
- Rule-based financial analyzer rather than a trained LLM.
- SQLite is intended for a lightweight, single-instance deployment.
- Financial recommendations are simplified and illustrative.

## Project Documentation

- ADR.md: Architecture decision records.
- AI_USAGE.md: AI assistance disclosure and interaction history.

## Corrective Iteration

Following Assignment 1 feedback, the application was revised
to correct bill recurrence, payment processing, monthly
rollover, template rendering, validation and HTTP error
handling.

Domain boundaries were strengthened, internal HTTP self-calls
were removed, and automated tests were expanded from 21 to 105.

The corrected application provides the baseline for the
subsequent deployment assignment.

## Assignment 2 Static Frontend

The Assignment 2 frontend is an independent static site in [`ui/`](ui/). It
uses vanilla HTML, CSS and JavaScript and calls the Budget Service on port 5001
and the Bills Service on port 5002 directly from the browser. It does not add
another application backend or access SQL Server directly.

For local development, install the project dependencies in the local Python
environment, copy `.env.example` to `.env` on a fresh checkout, and choose
three independent strong local SQL passwords. Use single quotes around
literal values in `.env`, especially passwords containing `$` or `#`.
Existing development databases need their existing passwords.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Fill the three raw password entries in .env before generating the URL fields.
python -m scripts.configure_compose_urls
docker compose up -d --build
```

The helper updates the two encoded fields in the ignored `.env` without
printing values. Compose uses the raw passwords only for database setup
and passes each service a separate `DATABASE_URL` with the encoded
password. Both URLs use `sqlserver:1433`, with `budget_user`/ `budget_db`
and `bills_user`/ `bills_db` respectively. Re-run the helper if you update
the raw inputs. A password change on an existing volume also requires
updating that SQL login. The initializer preserves existing logins.

Open <http://localhost:8080>. The stock `nginx:alpine` image mounts the
public assets and Nginx configuration read-only. It reverse-proxies
same-origin `/api/budget/*` and `/api/bills/*` requests to the two backend
containers. Docker service names are used only inside the Compose network and
are never exposed to browser JavaScript. No third application backend is
created.

For standalone static development, serve `ui/` on another port and use the
direct API origins in [`ui/config.js`](ui/config.js):

```powershell
python -m http.server 8081 --directory ui
```

Compose mounts [`ui/config.compose.js`](ui/config.compose.js) as `config.js`
for the Nginx proxy paths. For Azure Storage Static Website
deployment, provide the public Budget and Bills API origins in the deployed
configuration and set each API's `UI_ORIGIN` to the static site's HTTPS origin.
The APIs restrict CORS responses to that origin when called directly.

The host port bindings can be remapped for isolated verification with
`SQLSERVER_HOST_PORT`, `BUDGET_HOST_PORT`, `BILLS_HOST_PORT`, and
`UI_HOST_PORT`; their defaults remain 1433, 5001, 5002, and 8080.

The static UI preserves the original workflows: dashboard summaries, envelope
creation/allocation/spending, monthly rollover, simulated purchases, recurring
bill creation, payments, deactivation, and financial questions/insights.

## Azure SQL compatibility and resilience

The backend services use `DATABASE_URL` as their primary deployment contract.
The URL format is:

```text
mssql://<url-encoded-user>:<url-encoded-password>@<server>.database.windows.net:1433/<database>?encrypt=true&trustservercertificate=false
```

Azure SQL URLs require encryption and reject certificate bypass. The Azure
connection uses Microsoft's `mssql-python` driver with `Encrypt=yes` and
`TrustServerCertificate=no`. The adapter preserves the dictionary rows and
errors used by the Flask services. It disables pooling so closed sessions
can let serverless databases pause. Docker Compose uses `pymssql` and
continues to accept the existing
`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` variables when
`DATABASE_URL` is not set.

The local Compose database path remains `db/init.py`, which uses the local SQL
Server administrator and server-level logins. Azure SQL uses the separate
`db/azure_init.py` path against already-provisioned databases. It connects to
each database independently as an administrator, creates one contained user if
needed, and grants only `db_ddladmin`, `db_datareader`, and `db_datawriter` in
that database. It does not use `sa`, `CREATE LOGIN`, or cross-database `USE`.

For Azure initialization, provide the following only through a secure runtime
or CI environment; do not commit them:

```text
AZURE_BUDGET_ADMIN_DATABASE_URL
AZURE_BUDGET_DB_USER
AZURE_BUDGET_DB_PASSWORD
AZURE_BILLS_ADMIN_DATABASE_URL
AZURE_BILLS_DB_USER
AZURE_BILLS_DB_PASSWORD
```

The migration runner records versions per database and locks that database
while it applies pending files. Each migration and its version record
commit in one transaction. For manual Azure migrations, set
`BUDGET_MIGRATION_DATABASE_URL` and `BILLS_MIGRATION_DATABASE_URL` to the
appropriate service-specific URLs and invoke `db/migrate.py`. The backend
images run their own migrations with `DATABASE_URL` before starting
Gunicorn. Local Compose uses the initializer to run both migration sets
before the services start.

Web-service connection establishment retries only known transient failures,
including Azure SQL serverless cold-start codes 40613 and 40197, with bounded
exponential backoff. Authentication and configuration failures are not retried.
Health continues to return HTTP 503 when the database is unavailable. The
static UI retries only read-only GET requests for transient 502/503/504 or
network failures; financial write requests are never automatically retried.

## Assignment 2 API contracts

| Service | OpenAPI 3.0.3 document | Local base URL | Operations |
|---------|------------------------|----------------|------------|
| Budget | [services/budget/openapi.yaml](services/budget/openapi.yaml) | `http://localhost:5001` | 14 |
| Bills | [services/bills/openapi.yaml](services/bills/openapi.yaml) | `http://localhost:5002` | 10 |

The operation counts cover the explicit Flask GET and POST routes. Flask
also handles HEAD for GET routes and OPTIONS for browser preflight. Both
services return `status`, `db`, and `version` from `GET /health`. The
database readiness probe returns 200 when ready and 503 when it fails.
The Budget dashboard calls `GET /bills/due?days=30`. Budget financial
questions and insights call `GET /bills`. A failure of either required Bills
call is reported as a 503 JSON error by Budget.

### Step 22 verification (November 27, 2026)

The complete Python suite passed all **137 tests**, including 24 contract
tests. The contract suite parses the YAML, validates the OpenAPI documents
and their JSON examples, checks both Flask route maps, and validates
Flask test-client responses using SQL cursor and outbound HTTP fixtures.
Python 3.11 and `requirements-test.txt` provide the test environment for CI.

The standalone OpenAPI validation, all three JavaScript syntax checks, and
the Compose configuration check also passed.

```bash
python -m openapi_spec_validator services/budget/openapi.yaml services/bills/openapi.yaml
node --check ui/app.js
node --check ui/config.js
node --check ui/config.compose.js
docker compose config --quiet
```

Live Compose smoke tests checked both direct backend ports, both Nginx
health proxies, the UI homepage, and JSON POST preflights. Live success
and validation-error responses matched the documented schemas. SQL Server,
Budget, and Bills were healthy, and `db-init` exited with code 0.

### Step 22.1 validation hardening (November 27, 2026)

Both APIs return HTTP 400 with `{"error":"..."}` for invalid inputs.
Budget validates `start_date` and `end_date` before querying SQL Server.
Bills validates `payment_date` before looking up the bill. Use `YYYY-MM-DD`
for dates. Both services also accept compact ISO dates and ISO week dates.
An omitted or empty spending filter uses its existing default. An omitted,
null, or empty payment date uses today's date. An omitted, null, or empty
payment amount uses the bill amount. Database and Bills dependency failures
continue to use HTTP 503. Unexpected server exceptions use Flask's normal
error handling.

Assignment 2 §3 requires both domains to work end to end in the static UI.
The following decisions follow the existing domain rules.

- The bill form uses the API's maximum due day for each frequency. Weekly
  allows 7, biweekly 14, monthly 31, quarterly 90, and yearly 365.
- The 30-day dashboard total includes overdue active bills. The original
  bill query used an inclusive upper cutoff, and overdue amounts are still
  due. The dashboard label now says “Bills overdue or due within 30 days”.
- A simulated purchase with no matching category rule returns 200 with
  `status: uncategorized` and creates no transaction. The UI shows the API
  message and keeps the entered values. It reports “Purchase recorded”
  when the service records the transaction.

All **149 Python tests** passed, including **36 contract tests**. Both
OpenAPI documents validated with 14 Budget and 10 Bills operations. All
three JavaScript syntax checks, `docker compose config --quiet`, and
`git diff --check` passed. That historical checkpoint used the earlier local UI image. The current
Compose setup uses stock Nginx with read-only mounts.

```bash
docker compose up -d --no-deps --build --wait --wait-timeout 90 budget bills ui
```

Both live health checks returned 200. Live HTTP probes confirmed JSON 400
errors for invalid dates, wrong JSON types, malformed bodies, and out-of-range
amounts. The headless Chrome smoke test verified the live dashboard, visible
error messages inside both forms, and all five due-day limits. The browser
used simulated API responses to verify the two purchase notices.

## Assignment 2 Azure initial setup

### Step 23.1 resource group and static website (November 27, 2026)

Azure CLI confirmed the university sign-in, the existing subscription-level
Owner role, and an enabled Azure for Students subscription with its spending
limit on. The deployment guide replaces the period in the IE username
`hssmallela.ieu2024` with a hyphen for the prefix. It adds `rg-` for the
resource group and removes hyphens before appending `ui` for storage.

| Setting | Verified value |
|---------|----------------|
| `PREFIX` | `hssmallela-ieu2024` |
| `RESOURCE_GROUP` | `rg-hssmallela-ieu2024` |
| `UI_STORAGE` | `hssmallelaieu2024ui` |
| Resource group and storage region | Germany West Central (`germanywestcentral`) |
| Storage configuration | `StorageV2`, `Standard_LRS`, Hot, HTTPS only, minimum TLS 1.2 |
| Anonymous blob access | Disabled |
| Static Website | Enabled with `index.html` |
| HTTPS endpoint | [hssmallelaieu2024ui.z1.web.core.windows.net](https://hssmallelaieu2024ui.z1.web.core.windows.net/) |

The subscription policy allows Germany West Central, Denmark East, Austria
East, Italy North, and Switzerland North. Germany West Central offers
`Standard_LRS` for this subscription without restrictions and reported one
available Container Apps environment slot. Its Azure SQL capabilities
response restricted provisioning of `GP_S_Gen5_1` for this subscription.
Denmark East and Austria East advertised that serverless objective with a
0.5-vCore minimum. The guide permits a separate SQL region when the free offer
is unavailable in the main region. SQL region selection and free-offer
validation remain for the database milestone.

Run the Azure CLI commands from PowerShell with the verified Azure for
Students subscription selected. The registration and creation checks reuse
matching resources on rerun.

```powershell
$account = az account show --query '{id:id,name:name,state:state,signIn:user.name}' --output json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $account.name -ne 'Azure for Students' -or
    $account.state -ne 'Enabled' -or ($account.signIn -split '@', 2)[0] -ne 'hssmallela.ieu2024') {
    throw 'Select the enabled Azure for Students subscription for this assignment.'
}
$studentSubscription = $account.id
$deploymentRegion = 'germanywestcentral'
$deploymentGroup = 'rg-hssmallela-ieu2024'
$websiteAccount = 'hssmallelaieu2024ui'

az account show --query '{name:name,state:state}' --output table
az policy assignment list --scope "/subscriptions/$studentSubscription" `
    --disable-scope-strict-match true `
    --query "[?displayName=='Allowed resource deployment regions'].parameters.listOfAllowedLocations.value"

$providers = @('Microsoft.Storage', 'Microsoft.App', 'Microsoft.OperationalInsights',
               'Microsoft.Sql', 'Microsoft.ManagedIdentity')
foreach ($provider in $providers) {
    $state = az provider show --namespace $provider --subscription $studentSubscription `
        --query registrationState --output tsv
    if ($LASTEXITCODE -ne 0) { throw "Could not read $provider registration." }
    if ($state -eq 'NotRegistered') {
        az provider register --namespace $provider --subscription $studentSubscription --output none
        if ($LASTEXITCODE -ne 0) { throw "Could not register $provider." }
    }
}
az provider list --subscription $studentSubscription `
    --query "[?registrationState=='Registered'].namespace" --output table
az sql db list-editions --location $deploymentRegion --service-objective GP_S_Gen5_1 --available --output json
```

The final provider list contained all five required names. Wait for this
before running the resource commands.

```powershell
$groupExists = az group exists --name $deploymentGroup --subscription $studentSubscription --output tsv
if ($LASTEXITCODE -ne 0 -or $groupExists -notin @('true', 'false')) { throw 'Could not check the resource group.' }
if ($groupExists -eq 'true') {
    $actualRegion = az group show --name $deploymentGroup --subscription $studentSubscription `
        --query location --output tsv
    if ($LASTEXITCODE -ne 0 -or $actualRegion -ne $deploymentRegion) {
        throw 'The existing resource group must match the approved region.'
    }
    $existingAccount = az storage account list --resource-group $deploymentGroup `
        --subscription $studentSubscription --query "[?name=='$websiteAccount'].name" --output tsv
    if ($LASTEXITCODE -ne 0) { throw 'Could not check the existing storage accounts.' }
} else {
    $existingAccount = $null
}

if (-not $existingAccount) {
    $nameAvailable = az storage account check-name --name $websiteAccount `
        --subscription $studentSubscription --query nameAvailable --output tsv
    if ($LASTEXITCODE -ne 0 -or $nameAvailable -ne 'true') {
        throw 'The approved storage account name is unavailable.'
    }
}
if ($groupExists -eq 'false') {
    az group create --name $deploymentGroup --location $deploymentRegion `
        --subscription $studentSubscription --output none
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the resource group.' }
}
if (-not $existingAccount) {
    az storage account create --name $websiteAccount --resource-group $deploymentGroup `
        --location $deploymentRegion --subscription $studentSubscription `
        --kind StorageV2 --sku Standard_LRS --access-tier Hot --https-only true `
        --min-tls-version TLS1_2 --allow-blob-public-access false --output none
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the storage account.' }
}

$settings = az storage account show --name $websiteAccount --resource-group $deploymentGroup `
    --subscription $studentSubscription `
    --query '{location:location,state:provisioningState,kind:kind,sku:sku.name,tier:accessTier,httpsOnly:enableHttpsTrafficOnly,tls:minimumTlsVersion,anonymousBlobs:allowBlobPublicAccess}' `
    --output json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $settings.location -ne $deploymentRegion -or
    $settings.state -ne 'Succeeded' -or $settings.kind -ne 'StorageV2' -or
    $settings.sku -ne 'Standard_LRS' -or $settings.tier -ne 'Hot' -or
    $settings.httpsOnly -ne $true -or $settings.tls -notin @('TLS1_2', 'TLS1_3') -or
    $settings.anonymousBlobs -ne $false) {
    throw 'The storage account must match the approved settings.'
}

$website = az storage blob service-properties show --account-name $websiteAccount `
    --subscription $studentSubscription --auth-mode login --query staticWebsite --output json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Could not read the Static Website settings.' }
if ($website.enabled -ne $true -or $website.indexDocument -ne 'index.html') {
    az storage blob service-properties update --account-name $websiteAccount `
        --subscription $studentSubscription --auth-mode login --static-website true `
        --index-document index.html --output none
    if ($LASTEXITCODE -ne 0) { throw 'Could not enable Static Website hosting.' }
}
az storage blob service-properties show --account-name $websiteAccount `
    --subscription $studentSubscription --auth-mode login --query staticWebsite --output json
$websiteUrl = az storage account show --name $websiteAccount --resource-group $deploymentGroup `
    --subscription $studentSubscription --query primaryEndpoints.web --output tsv
curl.exe --head $websiteUrl
az resource list --subscription $studentSubscription --query '[].{name:name,type:type,region:location}' --output table
```

The rerun found the existing group and account with matching settings. At
the end of Step 23.1, Azure listed only the storage account. The HTTPS
probe returned `404 WebContentNotFound`, the expected response from the
enabled, empty website before UI deployment.

Static Website enablement has no separate fee. The empty site is expected to
cost approximately **USD 0 per month** at idle, with usage charges for storage,
operations, and applicable outbound transfer. The first-tier Germany West
Central Hot LRS retail rates observed were USD 0.0196 per GB-month and
USD 0.054 per 10,000 writes. The subscription spending limit is on.
[Azure Static Website pricing](https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blob-static-website#pricing) · [Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices)

### Step 23.3 Container Apps environment and Log Analytics (November 27, 2026)

Austria East was on the Azure for Students allowlist and had one available
Container Apps environment slot. It also reported eligibility for the
intended SQL serverless SKU. The requested setup places the environment and
workspace in Austria East and the static website storage in Germany West
Central, in the same assignment resource group. The deployment guide's
default layout places non-SQL resources in one region.

| Setting | Verified value |
|---------|----------------|
| Resource group | `rg-hssmallela-ieu2024` |
| Container Apps environment | `hssmallela-ieu2024-env` |
| Environment region and provisioning state | Austria East (`austriaeast`), `Succeeded` |
| Environment configuration | Express mode with built-in `Consumption` (confirmed by Azure readback) |
| Logs destination | `log-analytics` |
| Auto-created workspace | `workspace-rghssmallelaieu2024KkRy` |
| Workspace region and provisioning state | Austria East (`austriaeast`), `Succeeded` |
| Workspace pricing | `PerGB2018` pay-as-you-go |
| Workspace retention and daily cap | 30 days, 0.1 GB/day, `RespectQuota` |
| Container Apps at environment creation | 0 |
| Subscription spending limit | `On` |

Azure CLI 2.93.0 created and linked the workspace in the assignment group
when the environment was created with `--logs-destination log-analytics`.
The final inventory contained the storage account, the environment, and one
workspace. Azure reported the built-in Consumption profile, zone redundancy
off, and an empty custom subnet and private endpoint configuration.

The provisioning commands below check for an existing environment or
workspace before invoking automatic creation. On the deployed setup, use the
verification block.

```powershell
$account = az account show --query '{id:id,name:name,state:state,signIn:user.name}' --output json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $account.name -ne 'Azure for Students' -or
    $account.state -ne 'Enabled' -or ($account.signIn -split '@', 2)[0] -ne 'hssmallela.ieu2024') {
    throw 'Select the enabled Azure for Students subscription for this assignment.'
}
$studentSubscription = $account.id
$deploymentGroup = 'rg-hssmallela-ieu2024'
$environmentName = 'hssmallela-ieu2024-env'
$environmentRegion = 'austriaeast'

$resourceTypes = @(az resource list --resource-group $deploymentGroup --subscription $studentSubscription `
    --query '[].type' --output tsv --only-show-errors)
if ($LASTEXITCODE -ne 0) { throw 'Could not check the existing resources.' }
if ($resourceTypes -contains 'Microsoft.App/managedEnvironments' -or
    $resourceTypes -contains 'Microsoft.OperationalInsights/workspaces') {
    throw 'An environment or workspace already exists. Check the current resources before provisioning.'
}
az containerapp env create --name $environmentName --resource-group $deploymentGroup `
    --location $environmentRegion --subscription $studentSubscription `
    --enable-workload-profiles true --logs-destination log-analytics --no-wait --output none --only-show-errors
if ($LASTEXITCODE -ne 0) { throw 'Environment creation failed. Check the inventory for any workspace Azure created.' }
```

Once the environment reports `Succeeded`, verify the workspace association
and apply retention and the ingestion cap.

```powershell
$environmentResult = az containerapp env show --name $environmentName --resource-group $deploymentGroup `
    --subscription $studentSubscription `
    --query '{state:properties.provisioningState,destination:properties.appLogsConfiguration.destination,workspaceId:properties.appLogsConfiguration.logAnalyticsConfiguration.customerId}' `
    --output json --only-show-errors | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $environmentResult.state -ne 'Succeeded' -or
    $environmentResult.destination -ne 'log-analytics' -or -not $environmentResult.workspaceId) {
    throw 'The environment must be ready and have a Log Analytics destination.'
}
$workspaceRecords = az monitor log-analytics workspace list --resource-group $deploymentGroup `
    --subscription $studentSubscription --query '[].{name:name,workspaceId:customerId,sku:sku.name}' `
    --output json --only-show-errors | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or @($workspaceRecords).Count -ne 1 -or
    $workspaceRecords[0].workspaceId -ne $environmentResult.workspaceId -or
    $workspaceRecords[0].sku -ne 'PerGB2018') {
    throw 'Expected a single associated pay-as-you-go workspace.'
}
$workspaceName = $workspaceRecords[0].name
az monitor log-analytics workspace update --resource-group $deploymentGroup --workspace-name $workspaceName `
    --subscription $studentSubscription --retention-time 30 --quota 0.1 --output none --only-show-errors
if ($LASTEXITCODE -ne 0) { throw 'Could not configure the Log Analytics workspace.' }

az containerapp env show --name $environmentName --resource-group $deploymentGroup `
    --subscription $studentSubscription `
    --query '{name:name,region:location,state:properties.provisioningState,profiles:properties.workloadProfiles[].name,logs:properties.appLogsConfiguration.destination}' `
    --output json --only-show-errors
az monitor log-analytics workspace show --resource-group $deploymentGroup --workspace-name $workspaceName `
    --subscription $studentSubscription `
    --query '{name:name,region:location,sku:sku.name,state:provisioningState,retention:retentionInDays,dailyCapGB:workspaceCapping.dailyQuotaGb,ingestionStatus:workspaceCapping.dataIngestionStatus}' `
    --output json --only-show-errors
```

The environment has no fixed compute charge with its built-in Consumption
profile. Expected idle cost for the environment and workspace is
approximately USD 0 monthly. Austria East retail rates for future active
apps were USD 0.000031 per vCPU-second, USD 0.000004 per GiB-second, and
USD 0.40 per million requests outside the included allowances. Analytics
Logs ingestion was USD 2.99/GB after the first 5 GB per billing account each
month. Thirty-day retention is within included retention. The 0.1 GB/day
cap allows about 3.1 GB in a 31-day month at the cap, enough headroom for
routine debugging of the two small services. Azure can ingest some data
above the cap before it pauses billable collection until the daily reset.
[Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing) · [Azure Monitor pricing](https://azure.microsoft.com/en-us/pricing/details/monitor/) · [Daily cap behavior](https://learn.microsoft.com/en-us/azure/azure-monitor/logs/daily-cap) · [Azure Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices)

See the [November 29 SQL checkpoint](#steps-232-and-24-azure-sql-checkpoint-november-29-2026)
for the logical server and the free database provisioning result.

### Step 25 managed identity and GitHub OIDC (November 28, 2026)

Azure created the user-assigned identity `hssmallela-ieu2024-github` in
Austria East in `rg-hssmallela-ieu2024`. Azure CLI read it back and Entra
reported principal type `ManagedIdentity` with zero password credentials.
GitHub confirmed that `Harim2006` has administrator access to
`Harim2006/finance_tracker`, which has `main` as its default branch.

| Azure role | Verified scope |
|---|---|
| Contributor | Resource group `rg-hssmallela-ieu2024` |
| Storage Blob Data Contributor | Storage account `hssmallelaieu2024ui` |

The group role authorizes Azure Resource Manager deployments. The storage
role grants the blob data operations needed for future uploads to the
`$web` container using `--auth-mode login`.
[Azure CLI blob authorization](https://learn.microsoft.com/en-us/azure/storage/blobs/authorize-data-operations-cli)

Both federated credentials use issuer `https://token.actions.githubusercontent.com`
and one audience, `api://AzureADTokenExchange`.

| Credential | Exact subject |
|---|---|
| `github-main` | `repo:Harim2006/finance_tracker:ref:refs/heads/main` |
| `github-main-immutable` | `repo:Harim2006@233911595/finance_tracker@1404801904:ref:refs/heads/main` |

The assignment guide calls for both subject formats. GitHub reports the
immutable default for this repository. The two exact matches restrict
token exchange to `refs/heads/main`.
[GitHub OIDC subject claims](https://docs.github.com/en/actions/reference/security/oidc)

In local PowerShell, use the verified Azure for Students session. If GitHub
CLI needs a session, complete its browser sign-in with a repository admin
account.

```powershell
$gh = Join-Path $env:LOCALAPPDATA 'Programs\GitHub CLI\gh.exe'
# Run this if GitHub CLI needs a session.
# & $gh auth login --hostname github.com --web --git-protocol https
& $gh auth status
$repo = 'Harim2006/finance_tracker'
$github = & $gh api "repos/$repo" | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $github.full_name -cne $repo -or -not $github.permissions.admin -or
    $github.owner.id -ne 233911595 -or $github.id -ne 1404801904 -or $github.default_branch -cne 'main') {
    throw 'Use the expected repository and an administrator account.'
}
& $gh api "repos/$repo/actions/oidc/customization/sub"

$account = az account show -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $account.name -ne 'Azure for Students' -or
    $account.state -ne 'Enabled' -or ($account.user.name -split '@', 2)[0] -ne 'hssmallela.ieu2024') {
    throw 'Select the enabled Azure for Students subscription for this assignment.'
}
$sub = $account.id
$group = 'rg-hssmallela-ieu2024'
$storage = 'hssmallelaieu2024ui'
$name = 'hssmallela-ieu2024-github'
```

The setup checks the existing identity, role assignments and federated
credentials and creates missing entries.

```powershell
$identities = az identity list --subscription $sub -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Could not list managed identities.' }
$existingIdentity = @($identities | Where-Object { $_.name -eq $name })
if ($existingIdentity.Count -eq 0) {
    az identity create --name $name --resource-group $group --location austriaeast --subscription $sub -o none
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the managed identity.' }
} elseif ($existingIdentity.Count -ne 1 -or $existingIdentity[0].location -cne 'austriaeast' -or
    $existingIdentity[0].resourceGroup -ne $group) {
    throw 'The existing managed identity must match the approved group and region.'
}
$identity = az identity show --name $name --resource-group $group --subscription $sub -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $identity.tenantId -ne $account.tenantId -or -not $identity.principalId) {
    throw 'Could not verify the managed identity.'
}
$groupScope = az group show --name $group --subscription $sub --query id -o tsv
if ($LASTEXITCODE -ne 0 -or -not $groupScope) { throw 'Could not resolve the resource group scope.' }
$storageScope = az storage account show --name $storage --resource-group $group --subscription $sub --query id -o tsv
if ($LASTEXITCODE -ne 0 -or -not $storageScope) { throw 'Could not resolve the storage account scope.' }
$scopes = [ordered]@{ Contributor = $groupScope; 'Storage Blob Data Contributor' = $storageScope }
$roles = az role assignment list --assignee-object-id $identity.principalId --all --fill-principal-name false `
    --subscription $sub -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Could not list role assignments.' }
foreach ($role in $roles) {
    if ($role.scope -ne $scopes[$role.roleDefinitionName] -or $role.condition) {
        throw 'Unexpected role assignment on the managed identity.'
    }
}
foreach ($roleName in $scopes.Keys) {
    if (-not ($roles | Where-Object { $_.roleDefinitionName -ceq $roleName })) {
        az role assignment create --assignee-object-id $identity.principalId --assignee-principal-type ServicePrincipal `
            --role $roleName --scope $scopes[$roleName] --subscription $sub -o none
        if ($LASTEXITCODE -ne 0) { throw "Could not assign $roleName." }
    }
}

$issuer = 'https://token.actions.githubusercontent.com'
$audience = 'api://AzureADTokenExchange'
$subjects = [ordered]@{
    'github-main' = "repo:$($github.full_name):ref:refs/heads/main"
    'github-main-immutable' = "repo:$($github.owner.login)@$($github.owner.id)/$($github.name)@$($github.id):ref:refs/heads/main"
}
$credentials = az identity federated-credential list --identity-name $name --resource-group $group `
    --subscription $sub -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Could not list federated credentials.' }
foreach ($credential in $credentials) {
    if ($credential.name -cnotin $subjects.Keys -or $credential.subject -cne $subjects[$credential.name] -or
        $credential.issuer -cne $issuer -or ($credential.audiences -join ',') -cne $audience) {
        throw 'Unexpected federated credential on the managed identity.'
    }
}
foreach ($credentialName in $subjects.Keys) {
    if (-not ($credentials | Where-Object { $_.name -ceq $credentialName })) {
        az identity federated-credential create --name $credentialName --identity-name $name --resource-group $group `
            --subscription $sub --issuer $issuer --audiences $audience --subject $subjects[$credentialName] -o none
        if ($LASTEXITCODE -ne 0) { throw "Could not create $credentialName." }
    }
}
```

Pass the Azure identifiers to GitHub CLI through standard input and list
the resulting Actions secrets by name.

```powershell
$secrets = [ordered]@{
    AZURE_CLIENT_ID = $identity.clientId
    AZURE_TENANT_ID = $account.tenantId
    AZURE_SUBSCRIPTION_ID = $sub
}
foreach ($key in $secrets.Keys) {
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $gh
    $start.Arguments = "secret set $key --repo $repo --app actions"
    $start.UseShellExecute = $false
    $start.RedirectStandardInput = $true
    $process = [System.Diagnostics.Process]::Start($start)
    try {
        $process.StandardInput.Write([string]$secrets[$key])
        $process.StandardInput.Close()
        $process.WaitForExit()
        if ($process.ExitCode -ne 0) { throw "Could not set $key." }
    } finally {
        $process.Dispose()
    }
}
& $gh variable set PREFIX --repo $repo --body 'hssmallela-ieu2024'
& $gh variable set RESOURCE_GROUP --repo $repo --body $group
& $gh variable set UI_STORAGE --repo $repo --body $storage
& $gh secret list --repo $repo --app actions --json name
& $gh variable list --repo $repo --json 'name,value'
& $gh api "repos/$repo/actions/workflows" --jq .total_count
```

The GitHub readback showed the three Actions secret names above and exactly
three repository variables with the values supplied in the commands. Azure
readback showed exactly the two role assignments and the two federated
credentials above. The inventory contained the identity, storage account,
Container Apps environment and Log Analytics workspace. The Azure for
Students spending limit was `On`, and the empty Static Website returned
HTTP 404.

```powershell
az role assignment list --assignee-object-id $identity.principalId --all --fill-principal-name false `
    --subscription $sub --query '[].{role:roleDefinitionName,scope:scope}' -o table
az role assignment list --assignee-object-id $identity.principalId --scope "/subscriptions/$sub" `
    --include-inherited --fill-principal-name false --subscription $sub --query '[].{role:roleDefinitionName,scope:scope}' -o table
az identity federated-credential list --identity-name $name --resource-group $group --subscription $sub `
    --query '[].{name:name,issuer:issuer,subject:subject,audiences:audiences}' -o json
az ad sp show --id $identity.principalId --query servicePrincipalType -o tsv
$passwordCredentials = az ad sp show --id $identity.principalId --query passwordCredentials -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $passwordCredentials) { throw 'Expected zero password credentials.' }
az rest --method get --url "https://management.azure.com/subscriptions/${sub}?api-version=2022-12-01" `
    --query '{state:state,spendingLimit:subscriptionPolicies.spendingLimit}' -o json
az resource list --subscription $sub --query '[].{name:name,type:type,region:location}' -o table
```

The managed identity adds USD 0 in infrastructure charges. The first live
rollout verified the main-branch token exchange and the storage data role.

[Managed identity pricing](https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview)

## Step 26 CI and system manifest

For single-service development, prepare the same local `.env` used by
Compose and run `docker compose up -d --build budget` or
`docker compose up -d --build bills`. Compose starts SQL Server and
`db-init` as dependencies. Test `http://localhost:5001/health` for
Budget or `http://localhost:5002/health` for Bills. Start Bills as well
when exercising Budget's dashboard summary or financial analysis.

[system.yaml](system.yaml) records the UI, both services, their configuration,
the Budget-to-Bills HTTP dependency, and the Azure names. The resource group
`rg-hssmallela-ieu2024`, Static Website storage `hssmallelaieu2024ui`, and
Container Apps environment `hssmallela-ieu2024-env` are provisioned. The
pipeline deployed the static website and both apps. Their names and
public origins match the manifest and the live readback.

The SQL logical server `hssmallela-ieu2024-sql` and both databases have since
been provisioned. See the [SQL checkpoint](#steps-232-and-24-azure-sql-checkpoint-november-29-2026)
for the database settings.

| Azure SQL resource | Name |
|---|---|
| Budget database | `hssmallela-ieu2024-budget-db` |
| Bills database | `hssmallela-ieu2024-bills-db` |

The manifest uses an empty string for `BILLS_URL` because the schema
requires a scalar default and Budget requires this setting at runtime.
Compose supplies `http://bills:5002`. The manifest records the five-second
HTTP read timeout and the separate two-second connect timeout.

The [CI workflow](.github/workflows/ci.yml) runs on non-`main` pushes and
pull requests. It installs pinned Python test dependencies, runs Ruff and
all Python tests, validates the two OpenAPI documents and the manifest, and
checks all JavaScript files. It enforces a 70% statement coverage threshold
independently for each backend. The Budget gate measures the envelope
domain and the service's financial analyzer. The Bills gate measures
recurrence, payment and projection logic.

| Service | Local statement coverage |
|---|---:|
| Budget | 99.00% |
| Bills | 91.78% |

Run these commands from the repository root with Python 3.11, Node.js,
Docker Compose 2.24.4 or later, and actionlint available.

```text
python -m pip install -r requirements-test.txt
python -m pip check
python -m ruff check services/budget services/bills scripts
python -m coverage run -m unittest discover
python -m coverage report --include="services/budget/budget_domain.py,services/budget/llm_analyzer.py" --precision=2 --fail-under=70
python -m coverage report --include="services/bills/bill_domain.py" --precision=2 --fail-under=70
python -m openapi_spec_validator services/budget/openapi.yaml services/bills/openapi.yaml
python scripts/validate_manifest.py
node --check ui/app.js
node --check ui/config.js
node --check ui/config.compose.js
python scripts/check_compose.py
actionlint .github/workflows/ci.yml
git diff --check
```

The Compose check generates disposable local SQL credentials and tests
with a new project, an empty environment file, and SQL Server storage in
memory. It validates Compose, builds Budget, Bills and the database
initializer, and exercises the stock Nginx frontend. It verifies API
proxy recovery after recreating both backends with Nginx left running. After both services are healthy, it creates
a bill through the UI proxy and verifies that Budget's dashboard reflects
it via the live Bills HTTP endpoint. It stops Bills and checks that Budget
returns its documented dependency error, stays healthy and can still
write an envelope. The test stack uses an ephemeral loopback port and
cleans up its own containers, network, and local image tags.

The deployment workflow calls CI with `publish: true` on a
`main` push. The publishing matrix requires both CI jobs to pass for that
same commit. Only those publishing jobs receive `packages: write`.
They use the built-in GitHub token to push
`ghcr.io/harim2006/finance-budget:<commit-sha>` and
`ghcr.io/harim2006/finance-bills:<commit-sha>` with `provenance: false`.
Feature pushes and pull requests exercise the local image builds.
[GitHub reusable workflows](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)

## Step 27.1 Container App placeholders (November 28, 2026)

Azure provisioned both apps in `rg-hssmallela-ieu2024`, in the existing
`hssmallela-ieu2024-env` environment in Austria East.

| Container App | Azure provisioning | Verified public HTTPS endpoint |
|---|---|---|
| `hssmallela-ieu2024-budget` | `Succeeded` | [Budget placeholder](https://hssmallela-ieu2024-budget.nicesea-27dca337.austriaeast.azurecontainerapps.io/) |
| `hssmallela-ieu2024-bills` | `Succeeded` | [Bills placeholder](https://hssmallela-ieu2024-bills.nicesea-27dca337.austriaeast.azurecontainerapps.io/) |

Both apps use `mcr.microsoft.com/k8se/quickstart:latest` with `0.25` vCPU
and `0.5 GiB` per replica on the built-in Consumption profile. Each has
one active revision and scales from zero to one replica. External HTTPS
targets port `80` on the placeholder. Azure reports `allowInsecure: false`
and both HTTP endpoints redirected to HTTPS with status `301`. Both HTTPS
requests returned `200` and the Microsoft quickstart landing page. These
checks describe the initial placeholders. The live APIs now serve the
SHA-tagged images and health endpoints listed below.
[Microsoft quickstart](https://learn.microsoft.com/en-us/azure/container-apps/get-started)

The apps have `UI_ORIGIN=https://hssmallelaieu2024ui.z1.web.core.windows.net`,
with no trailing slash, for application-level CORS. Budget also has
`BILLS_URL` set to the Bills HTTPS origin from the table. Budget's current
code uses a two-second connection timeout and a five-second read timeout.
Those are code settings. Ingress-level CORS, custom health probes and
database secrets are unset on both placeholders.

The commands below show the initial creation from PowerShell with the
verified Azure for Students subscription selected. The preflight found
zero apps and one Consumption profile. The environment quota endpoint
returned an empty usage list, so it supplied no numerical Consumption
limit. Azure accepted both app creations.
[Container Apps quotas](https://learn.microsoft.com/en-us/azure/container-apps/quotas)

```powershell
$account = az account show -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $account.name -ne 'Azure for Students' -or
    $account.state -ne 'Enabled' -or ($account.user.name -split '@', 2)[0] -ne 'hssmallela.ieu2024') {
    throw 'Select the enabled Azure for Students subscription for this assignment.'
}
$sub = $account.id
$group = 'rg-hssmallela-ieu2024'
$environmentName = 'hssmallela-ieu2024-env'
$bills = 'hssmallela-ieu2024-bills'
$budget = 'hssmallela-ieu2024-budget'

$environment = az containerapp env show --name $environmentName --resource-group $group --subscription $sub -o json | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or $environment.properties.provisioningState -ne 'Succeeded' -or
    ($environment.location -replace ' ') -ne 'austriaeast' -or
    @($environment.properties.workloadProfiles).Count -ne 1 -or
    $environment.properties.workloadProfiles[0].name -ne 'Consumption') {
    throw 'The existing Austria East Consumption environment must be ready.'
}
$limit = az rest --method get --url "https://management.azure.com/subscriptions/${sub}?api-version=2022-12-01" `
    --query subscriptionPolicies.spendingLimit -o tsv
if ($LASTEXITCODE -ne 0 -or $limit -ne 'On') { throw 'The spending limit must be On.' }
az containerapp env list-usages --name $environmentName --resource-group $group --subscription $sub -o json
if ($LASTEXITCODE -ne 0) { throw 'Could not check environment usage.' }
$existing = @(az containerapp list --subscription $sub --query '[].name' -o tsv)
if ($LASTEXITCODE -ne 0 -or $existing.Count) { throw 'Use the verification commands for existing apps.' }
$site = az storage account show --name hssmallelaieu2024ui --resource-group $group --subscription $sub --query primaryEndpoints.web -o tsv
if ($LASTEXITCODE -ne 0 -or $site -ne 'https://hssmallelaieu2024ui.z1.web.core.windows.net/') {
    throw 'Could not verify the Static Website endpoint.'
}
$origin = ([uri]$site).GetLeftPart([System.UriPartial]::Authority)
$settings = @('--resource-group', $group, '--subscription', $sub, '--environment', $environment.id,
    '--workload-profile-name', 'Consumption', '--image', 'mcr.microsoft.com/k8se/quickstart:latest',
    '--cpu', '0.25', '--memory', '0.5Gi', '--min-replicas', '0', '--max-replicas', '1',
    '--ingress', 'external', '--transport', 'auto', '--allow-insecure', 'false', '--target-port', '80')

az containerapp create --name $bills @settings --env-vars "UI_ORIGIN=$origin" --only-show-errors -o none
if ($LASTEXITCODE -ne 0) { throw 'Could not create the Bills placeholder.' }
$billsFqdn = az containerapp show --name $bills --resource-group $group --subscription $sub --query properties.configuration.ingress.fqdn -o tsv
if ($LASTEXITCODE -ne 0 -or $billsFqdn -notlike "$bills.*.azurecontainerapps.io") {
    throw 'Could not verify the Bills FQDN.'
}
az containerapp create --name $budget @settings --env-vars "UI_ORIGIN=$origin" "BILLS_URL=https://$billsFqdn" --only-show-errors -o none
if ($LASTEXITCODE -ne 0) { throw 'Could not create the Budget placeholder.' }
```

Run these verification commands with `$sub`, `$group`, `$budget` and
`$bills` set as above.

```powershell
foreach ($name in @($budget, $bills)) {
    az containerapp show --name $name --resource-group $group --subscription $sub `
        --query '{state:properties.provisioningState,profile:properties.workloadProfileName,ingress:properties.configuration.ingress,scale:properties.template.scale,resources:properties.template.containers[0].resources,image:properties.template.containers[0].image}' -o json
    if ($LASTEXITCODE -ne 0) { throw "Could not read $name." }
    $fqdn = az containerapp show --name $name --resource-group $group --subscription $sub --query properties.configuration.ingress.fqdn -o tsv
    if ($LASTEXITCODE -ne 0 -or -not $fqdn) { throw "Could not verify $name." }
    (Invoke-WebRequest -UseBasicParsing -Uri "https://$fqdn/" -TimeoutSec 45).StatusCode
    curl.exe --silent --show-error --head "http://$fqdn/"
}
az containerapp list --subscription $sub --query '[].name' -o table
az resource list --subscription $sub --query '[].{name:name,type:type,region:location}' -o table
python scripts/validate_manifest.py
```

Azure listed exactly two Container Apps and the existing environment,
workspace, storage account and managed identity. The Azure for Students
spending limit was `On`. Expected additional idle compute cost is USD 0
with zero replicas. Active replica time and external requests draw from
the subscription's monthly grants of 180,000 vCPU-seconds, 360,000
GiB-seconds and two million requests. This sizing gives up to about 200
combined replica-hours within the compute grants when the subscription
has no other Container Apps compute usage. Log ingestion uses the existing
workspace and its 0.1 GB/day cap.
[Azure Container Apps billing](https://learn.microsoft.com/en-us/azure/container-apps/billing)

The verified main deployment replaced both placeholders and uploaded the
frontend. See [live results](#verified-azure-deployment).

## Steps 23.2 and 24 Azure SQL checkpoint (November 29, 2026)

Azure provisioned `hssmallela-ieu2024-sql.database.windows.net` in Austria
East in `rg-hssmallela-ieu2024`. The logical server is `Ready` and has a TLS
1.2 minimum. The Azure for Students spending limit is `On`. The
administrator and application credentials are protected with Windows DPAPI
under `%LOCALAPPDATA%\FinanceTracker\AzureSql`.

Azure reported `FreeLimitQuota` of one with zero slots used, and the
Austria East capability data listed `GP_S_Gen5_1` as available for standard
serverless use. The free Budget request reached terminal failure with
`ProvisioningDisabled` for the requested objective or region. The
November 29 capability readback listed standard `GP_S_Gen5_1` in Austria
East and Denmark East without an advertised free option. Germany West
Central, Italy North and Switzerland North advertised the free option and
marked provisioning restricted for this subscription.

The student confirmed in the Azure portal that this subscription could
not create SQL servers in Germany West Central, Italy North, or
Switzerland North. The student then authorized two standard serverless
databases against the existing student credit. This deviates from the
assignment's two-free-database requirement because the required free SKU
could not be provisioned on this subscription. Professor approval for
the deviation has not been recorded.
[Azure SQL capabilities API](https://learn.microsoft.com/en-us/rest/api/sql/capabilities/list-by-location)

| Verified setting | Budget and Bills |
|---|---|
| Database names | `hssmallela-ieu2024-budget-db` and `hssmallela-ieu2024-bills-db` |
| Logical server and region | `hssmallela-ieu2024-sql`, Austria East |
| Tier and compute | General Purpose serverless `GP_S_Gen5_1`, 0.5–1 vCore |
| Data and backup storage | 2 GiB maximum per database, locally redundant backups |
| Idle auto-pause | 60 minutes, the shortest published for this SKU in Austria East |
| Billing | Standard serverless, billed to Azure for Students credit |

The following PowerShell shows the initial server creation and approved
standard database provisioning. The existing deployment can be checked
with `az sql server show` and `az sql db list`.

```powershell
$sub = az account show --query id -o tsv
$group = 'rg-hssmallela-ieu2024'
$server = 'hssmallela-ieu2024-sql'
$region = 'austriaeast'
$arm = "https://management.azure.com/subscriptions/$sub"

# Initial creation. On the existing server, use az sql server show.
$credentialPath = Join-Path $env:LOCALAPPDATA 'FinanceTracker\AzureSql\hssmallela-ieu2024-sql.clixml'
$records = Import-Clixml -LiteralPath $credentialPath
$token = az account get-access-token --resource 'https://management.azure.com/' --subscription $sub --query accessToken -o tsv
try {
    $payload = @{ location = $region; properties = @{
        administratorLogin = $records.Admin.UserName
        administratorLoginPassword = $records.Admin.GetNetworkCredential().Password
        minimalTlsVersion = '1.2'
        publicNetworkAccess = 'Enabled'
    }} | ConvertTo-Json -Depth 4 -Compress
    $serverUri = "$arm/resourceGroups/$group/providers/Microsoft.Sql/servers/${server}?api-version=2025-01-01"
    $null = Invoke-WebRequest -UseBasicParsing -Method Put -Uri $serverUri `
        -Headers @{ Authorization = "Bearer $token" } -ContentType 'application/json' -Body $payload
} finally { $payload = $null; $token = $null; $records = $null }

# For initial provisioning of the approved standard databases.
foreach ($database in @('hssmallela-ieu2024-budget-db', 'hssmallela-ieu2024-bills-db')) {
    az sql db create --name $database --server $server --resource-group $group --subscription $sub `
        --edition GeneralPurpose --family Gen5 --capacity 1 --compute-model Serverless --min-capacity 0.5 `
        --backup-storage-redundancy Local --auto-pause-delay 60 --max-size 2GB --use-free-limit false --no-wait -o none
    if ($LASTEXITCODE -ne 0) { throw "Database request failed for $database." }
}
az sql db list --server $server --resource-group $group --subscription $sub --query '[].{name:name,status:status}' -o table
az sql server firewall-rule list --server $server --resource-group $group --subscription $sub --query '[].name' -o table
```

#### Azure user, TLS and migration evidence

Both application principals authenticated to their own database with
contained authentication. `budget_user` and `bills_user` each have exactly
`db_ddladmin`, `db_datareader` and `db_datawriter`. Both attempts to use
one login against the other database failed with SQL error `18456`.
Windows' native SQL client connected with certificate validation enabled.
The Microsoft Python driver also connected with validation enabled and
both Azure SQL databases reported `encrypt_option = TRUE` for those
sessions. A disposable Linux backend image connected with each
application account and verified migration history, dictionary rows,
and update row counts. FreeTDS returned `20002` on the Azure path, so
Compose uses it for local SQL Server and Azure uses the Microsoft driver.
[Microsoft Python SQL driver](https://learn.microsoft.com/en-us/sql/connect/python/mssql-python/installation)

The Azure-services firewall rule uses Azure's special `0.0.0.0` endpoints.
Live checks used temporary rules scoped to a single developer address.
Readback after cleanup showed only `AllowAllWindowsAzureIps`. Connections
were closed after verification.
[Azure SQL network access controls](https://learn.microsoft.com/en-us/azure/azure-sql/database/network-access-controls-overview)

| Azure database | Durable schema version | Applied at UTC |
|---|---|---|
| Budget | `001_initial.sql` | 2026-11-29 18:53:27.351132 |
| Bills | `001_initial.sql` | 2026-11-29 18:53:28.017109 |

The existing migration runner applied each baseline with the contained
user. Reruns skipped the applied version and left its timestamp
unchanged. A deliberately failing Budget DDL migration rolled back and
left neither the probe table nor a version entry.

Bills `002_frequency_due_day.sql` was executed in a transaction on Azure
and verified before rollback. The synthetic annual bill and its unpaid
payment remained identical, with counts of `1 → 1` for each. The bill
has ID `1`, amount `45.50`, due day `25` and date `2026-12-06`. Azure
rejected yearly day `365` under `001` with constraint error `547` and
accepted it under `002`. Rollback kept the durable Bills database at
`001` and retained the unchanged fixture. The first successful backend rollout applied `002` at startup. See the
[logged rollout and preserved rows](#verified-azure-deployment).

#### Secure setup commands

With the existing Azure for Students CLI session selected, install the
administrative requirements in the local Python environment. Provide
the `AZURE_*` variables listed in the [Azure SQL compatibility section](#azure-sql-compatibility-and-resilience)
through the process environment from the protected credential store,
and invoke `db/azure_init.py`. The administrator URLs connect to each
database independently. Build URLs using the encoded user and password
components, and keep the complete values in process memory.

```powershell
python -m pip install -r db/requirements.txt
$firewall = @('--server', $server, '--resource-group', $group, '--subscription', $sub)
az sql server firewall-rule create @firewall --name AllowAllWindowsAzureIps `
    --start-ip-address 0.0.0.0 --end-ip-address 0.0.0.0 -o none

# Substitute the current developer address only for a setup session.
$developerIp = '<developer-public-ipv4>'
$rule = 'finance-step24-' + [guid]::NewGuid().ToString('N').Substring(0, 12)
try {
    az sql server firewall-rule create @firewall --name $rule `
        --start-ip-address $developerIp --end-ip-address $developerIp -o none
    if ($LASTEXITCODE -ne 0) { throw 'Could not add the temporary rule.' }
    python db/azure_init.py
    if ($LASTEXITCODE -ne 0) { throw 'Contained-user setup failed.' }
} finally {
    az sql server firewall-rule delete @firewall --name $rule -o none
}
az sql server firewall-rule list @firewall --query '[].name' -o table
```

Set the repository Actions passwords through standard input using the
same [GitHub CLI procedure as Step 25](#step-25-managed-identity-and-github-oidc-november-28-2026).
GitHub lists `BUDGET_DB_PASSWORD` and `BILLS_DB_PASSWORD`. The
administrator credential stays in the local protected store. The Step 28
workflow percent-encodes each password as a URL component, builds the
`DATABASE_URL` in memory, and passes it through a Container Apps secret
reference.

#### Local migration evidence

In a disposable SQL Server with independent contained users, both users
had `db_ddladmin`, `db_datareader` and `db_datawriter` in their own database.
Both attempts to log in to the other database were denied with SQL error
`18456`. Bills migration `002_frequency_due_day.sql` ran after one
synthetic bill and one payment were committed under `001_initial.sql`.
Both counts stayed at one, with identical row values after the migration.
An annual due day of 365 failed under the original constraint and passed
under the new one. A synthetic failing DDL migration rolled back its
table and history entry.

| Local database | Verified migration history |
|---|---|
| `budget_db` | `001_initial.sql` |
| `bills_db` | `001_initial.sql`, `002_frequency_due_day.sql` |

Rerunning both sets left history versions and timestamps identical. The
existing Docker volumes were preserved. The live deployment and migration
log are recorded below.

#### Estimated cost for both standard databases

The Austria East retail rates were EUR 0.5152 per billed vCore-hour and
EUR 0.1230 per GB-month of General Purpose data storage. These examples
assume 2 GB storage per database and billed compute averaging 0.5 to
1 vCore during each database's awake time, including its idle delay.

| Monthly awake time per database | Estimated EUR per month, both databases |
|---|---:|
| Paused throughout | 0.49 |
| Low, 4 hours | 2.55–4.61 |
| Moderate, 30 hours | 15.95–31.40 |
| High, 120 hours | 62.32–124.14 |

Paused compute costs zero. Extra backup storage and unrelated Azure
usage are excluded. The student reported EUR 90 available before
provisioning. The spending limit remains enabled, and sufficiently high
usage can exhaust that credit and interrupt service. Persistent
connections and repeated SQL-backed `/health` requests can keep an otherwise
idle database awake. Use bounded deployment health checks and close
connections after each request.
[Azure retail prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) · [Serverless billing](https://learn.microsoft.com/en-us/azure/azure-sql/database/serverless-tier-billing) · [Student credit balance](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/azurestudents-subscription-disabled)

## Step 28 automated Azure deployment

[Azure CD](.github/workflows/cd.yml) runs on pushes to `main` in
`Harim2006/finance_tracker`. It calls the existing CI workflow with
publication enabled. Both the quality and Compose jobs must pass on the
same commit before the two publish jobs push `finance-budget` and
`finance-bills` to GHCR with the full commit SHA and `provenance: false`.
Feature pushes and pull requests run validation only.

The deployment job queues behind any active deployment, checks that its
commit still matches `main`, and checks both SHA tags anonymously before
logging in with the main-branch OIDC identity. CI uses the built-in token
for package writes. The deployment job uses repository read access and
`id-token: write`. Azure permissions come from the existing resource-group
Contributor role and the static-site account's Storage Blob Data Contributor
role. [GitHub job concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)

[The deployment script](scripts/deploy_azure.py) reads the existing Azure
endpoints and sends an HTTPS ARM update for each app. It passes each
percent-encoded, masked `DATABASE_URL` in memory as the ACA
`database-url` secret, with encryption required and certificate validation
enabled. The container environment holds a secret reference. Budget
receives the live Bills HTTPS origin. Each app gets the exact static
website origin for Flask CORS.

The new revisions use ports 5001 and 5002 and preserve public HTTPS,
no ingress CORS, Consumption, 0–1 replicas and 0.25 vCPU/0.5 GiB.
Each image applies its own migrations before starting Gunicorn. Azure SQL
connection retries during migration startup allow a paused database to
resume. Platform probes use TCP and the startup window allows up to four
minutes. During rollout the workflow allows eight minutes for both
database-backed `/health` checks to pass with the planned SHA and the
exact CORS origin. This polling is limited to deployment.
[Container Apps probes](https://learn.microsoft.com/en-us/azure/container-apps/health-probes)

After both backends pass, the workflow uses Entra authentication to upload
`index.html`, `app.js`, `styles.css`, and a generated `config.js` to
the literal `$web` container. The config contains only the two HTTPS
API origins. The script removes stale blobs from the dedicated website
container, then verifies its file inventory and compares all four assets
against their anonymously served contents.

### Import Assignment 1 history into local SQL Server

The optional importer uses a read-only SQLite source and the local
`db-init` container. It targets the initialized persistent SQL Server
databases in the current Compose project. Take a SQLite snapshot before
importing if the legacy application is still writing. Keep that snapshot
and a SQL Server backup. Preview first, then omit `--dry-run` to import.

```powershell
docker compose up -d --build sqlserver db-init
$source = (Resolve-Path -LiteralPath 'data/finance.db').Path
# Wait for the one-off db-init service to exit successfully.
docker compose wait db-init
docker compose run --rm --no-deps --volume "${source}:/import/source.sqlite:ro" db-init python db/import_sqlite.py /import/source.sqlite --dry-run
docker compose run --rm --no-deps --volume "${source}:/import/source.sqlite:ro" db-init python db/import_sqlite.py /import/source.sqlite
```

The preview checks SQLite integrity, foreign keys, value types and matching
IDs without writing. Applying inserts parents first, preserves explicit
identifiers and checks the SQL Server constraints in one transaction
across the two local databases. Conflicting IDs abort the import. Identical
rows are skipped on a repeat. SQLite currency converts to SQL Server
two-decimal precision, and the legacy `YYYY-MM` rollover value maps to the
first of that month. This operation is for local SQL Server. The public
Azure rollout and the startup migrations are separate.

Step 31 confirmed the local Assignment 1 SQLite source and verified
preview, import and repeat against disposable local SQL. The original demo
seed also yielded an identical repeat. Existing development volumes and
Azure data were untouched.

To reproduce the Assignment 1 demo seed, run
`python -m scripts.create_demo_sqlite data/demo.db` in the local Python
environment, then use `data/demo.db` as the source with the same preview
and import commands on empty local databases. The seed uses Assignment 1's
original envelopes, bills, initial unpaid payments and merchant rules.
Keep the same demo file for repeat imports, which preserve both generated
timestamps and IDs. The generator leaves existing files unchanged. The regular startup creates schema and logins
without inserting demo financial data into existing databases.

### Verified Azure deployment

The [public website](https://hssmallelaieu2024ui.z1.web.core.windows.net/)
serves the deployment from main commit
`1042295ba3c7150ded4e44babeb5e5225810d8ac`. Both health endpoints
returned HTTP 200 with this build SHA.

| Backend | HTTPS endpoint | Ingress target |
|---|---|---:|
| Budget | [Budget API](https://hssmallela-ieu2024-budget.nicesea-27dca337.austriaeast.azurecontainerapps.io/) | 5001 |
| Bills | [Bills API](https://hssmallela-ieu2024-bills.nicesea-27dca337.austriaeast.azurecontainerapps.io/) | 5002 |

[PR #1](https://github.com/Harim2006/finance_tracker/pull/1) passed CI.
Its [first CD run](https://github.com/Harim2006/finance_tracker/actions/runs/46302377080/attempts/1)
published both anonymously readable images and signed in through OIDC.
The Express environment rejected the custom revision suffix with HTTP 400
`ExpressRevisionSuffixNotSupported`.
[PR #2](https://github.com/Harim2006/finance_tracker/pull/2) let Azure
assign the revision name and compared the active revision's image and
public health SHA. The [successful run](https://github.com/Harim2006/finance_tracker/actions/runs/46303162433)
verified OIDC, both public SHA tags with provenance disabled, and delivery
of the four static website assets through the Entra-authenticated upload.

Bills startup logged `Applying 002_frequency_due_day.sql` and
`Migration successful` before Gunicorn. The SQL history recorded
`002` on November 29, 2026 at 19:53:12.9979639 UTC. The original
`001` entry was unchanged. The trusted constraint changed from a
single 1–31 range to frequency-specific ranges. Bill ID 1 remained
yearly, amount 45.50, due day 25, next due December 6, 2026. Its
original payment remained unpaid with that due date. Before and after,
each matching row count was one. Budget retained its original `001`.

The Chrome check verified the dashboard, both APIs, writes and persistence,
and the allowed browser origin. A synthetic bill increased the Budget
dashboard's Bills total from 45.50 to 58.00. After both Container Apps
reached zero replicas, Chrome loaded the dashboard in 7.75 seconds and
both health checks returned 200. A SQL pause/resume was outside the test
window. Step 31 queried Azure management metadata without connecting to
SQL. Both databases were Online, so a SQL pause/resume capture remains
pending. In isolated Compose, stopping Bills produced a JSON 503 from the
dependent dashboard while Budget health returned 200 and envelope
creation returned 201.

Both databases use standard General Purpose Gen5 serverless with
0.5–1 vCore, 2 GiB maximum storage, local backup redundancy, and
60-minute auto-pause. Austria East returned `ProvisioningDisabled`
for the free offer. The subscription reported one free slot, and the
other identified free-offer regions restricted server provisioning.
Student credit pays for standard serverless usage. The spending limit
is On, and professor approval for the pricing deviation is unrecorded.

Entra identity resolution and Azure role readback verified one
`Reader` assignment each for `amartini@faculty.ie.edu` and
`bserra@faculty.ie.edu`, scoped to `rg-hssmallela-ieu2024`.

The deployment passed 186 Python tests. Core coverage was 99.00% for
Budget and 91.78% for Bills. The Step 31 branch passed 189 Python tests
with the same coverage. See the [requirements audit](docs/assignment-2-audit.md)
for the evidence file names and submission gaps.

### First rollout and evidence

The checklist below records the first-rollout procedure. The completed
run and SQL comparison are in [Verified Azure deployment](#verified-azure-deployment).

1. Before the approved merge, get the Bills SQL baseline using the
   read-only queries below and the protected SQL credentials. If local
   access needs a temporary firewall rule, use a single-address rule and
   remove it when the queries finish, following the firewall pattern in
   [Step 24](#secure-setup-commands).
2. After review, an authorized merge into `main` triggers Azure CD
   automatically. Open the run for the resulting main SHA and retain
   its URL. Inspect the reusable CI jobs and both publish jobs.
3. If the anonymous pull check fails, check visibility in the settings
   for both GHCR packages. For a genuine private-package failure, retain
   the failed run URL and log, change both packages to **Public**, verify
   the failed run's SHA is still the tip of `main`, and rerun the failed
   deploy job. GitHub asks for confirmation in each package's settings
   under **Danger Zone → Change visibility**. If main has advanced, use
   the current main run. [Budget package](https://github.com/users/Harim2006/packages/container/package/finance-budget) · [Bills package](https://github.com/users/Harim2006/packages/container/package/finance-bills) · [GitHub package visibility](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility)
4. Retain the successful run URL and the public portions of the OIDC,
   revision, health and static-site verification steps. Run the
   readbacks below while the first Bills replica is still warm, and
   capture the startup log containing `Applying 002_frequency_due_day.sql`
   and `Migration successful` from that exact revision. If the replica
   scales to zero, query the same revision in the existing Azure Monitor
   console logs for the rollout time range.
5. Repeat the read-only SQL queries. Confirm Bills has `001_initial.sql`
   and `002_frequency_due_day.sql` with the original `001` timestamp,
   and that the synthetic bill and its payment have identical values and
   counts. Confirm Budget still has its own `001_initial.sql` history.
   Keep the before/after results alongside the Bills startup log.
6. Open the hosted site in a browser. In DevTools Network, confirm
   requests to **both** API origins succeed without CORS errors. In
   Dashboard, verify the hosted UI displays Budget totals and Bills due
   data. The Budget summary request below exercises Budget-to-Bills
   HTTP. Retain screenshots and the relevant status codes.
7. For partial-failure evidence, retain the CI Compose test that stops
   Bills, gets a JSON 503 from the dependent Budget summary, and
   confirms Budget health and envelope writes still work. For separate
   hosted failure evidence, use an explicitly approved fault window:
   pause Bills, verify the same 503 and independent Budget health, then
   restore Bills and verify both health endpoints and the summary.

```sql
-- Bills, before the main push and after the rollout.
SELECT version, applied_at FROM dbo.schema_migrations ORDER BY version;
SELECT id, name, amount, frequency, due_day, category, auto_pay,
       next_due_date, created_at, active
FROM dbo.bills WHERE id = 1;
SELECT id, bill_id, due_date, paid_date, amount_paid, status
FROM dbo.bill_payments WHERE bill_id = 1 ORDER BY id;
SELECT (SELECT COUNT(*) FROM dbo.bills WHERE id = 1) AS matching_bills,
       (SELECT COUNT(*) FROM dbo.bill_payments WHERE bill_id = 1) AS matching_payments;
-- Repeat the migration history SELECT separately in Budget.
```

```powershell
$repo = 'Harim2006/finance_tracker'
gh run list -R $repo --workflow cd.yml --branch main --limit 5
# Substitute the run ID for the approved main push, then watch it.
$run = '<run-id>'
gh run watch $run -R $repo --exit-status
gh run view $run -R $repo --json url,headSha,conclusion,jobs

$group = 'rg-hssmallela-ieu2024'
$prefix = 'hssmallela-ieu2024'
$origin = 'https://hssmallelaieu2024ui.z1.web.core.windows.net'
$api = @{}
foreach ($service in @('budget', 'bills')) {
    $app = "$prefix-$service"
    az containerapp show -g $group -n $app --query '{image:properties.template.containers[0].image,revision:properties.latestRevisionName,profile:properties.workloadProfileName,scale:properties.template.scale,resources:properties.template.containers[0].resources,probes:properties.template.containers[0].probes,allowInsecure:properties.configuration.ingress.allowInsecure,port:properties.configuration.ingress.targetPort,cors:properties.configuration.ingress.corsPolicy}' -o json
    $fqdn = az containerapp show -g $group -n $app --query properties.configuration.ingress.fqdn -o tsv
    $api[$service] = "https://$fqdn"
    curl.exe --fail-with-body -i -H "Origin: $origin" "$($api[$service])/health"
    curl.exe --fail-with-body -i -X OPTIONS -H "Origin: $origin" -H 'Access-Control-Request-Method: GET' "$($api[$service])/health"
    curl.exe --fail-with-body -i -H 'Origin: https://other.example' "$($api[$service])/health"
}
# Compare both health versions and image tags with headSha. The last
# request for each app should omit Access-Control-Allow-Origin.
$revision = az containerapp show -g $group -n "$prefix-bills" --query properties.latestRevisionName -o tsv
az containerapp logs show -g $group -n "$prefix-bills" --revision $revision --type console --tail 100 --format text
curl.exe --fail-with-body -i "$origin/"
curl.exe --fail-with-body "$origin/config.js"
curl.exe --fail-with-body -i -H "Origin: $origin" "$($api['budget'])/api/dashboard/summary"
```
