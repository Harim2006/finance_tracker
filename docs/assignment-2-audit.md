# Assignment 2 requirements audit

Audit date: November 29, 2026. Deployment baseline:
`1042295ba3c7150ded4e44babeb5e5225810d8ac`. This assessment uses the complete
assignment and individual Azure guide, the repository, the Step 29 live
captures, and Step 30–31 validation. Step 31 local changes are on
`a2-service-split`. The deployed SHA above is still the live baseline. **Satisfied** means verified at this
checkpoint. **Partially satisfied**, **unsatisfied**, and **unverified**
identify the remaining work or evidence. This is an audit, not a grade.

## Implementation and operation

| Requirement | Assignment | Implementation | Supporting evidence | Status | Remaining action |
|---|---|---|---|---|---|
| Same repository, Python/Flask and two domain processes with separate manifests and Dockerfiles | §§1a, 1d, 2 | `services/budget`, `services/bills`, ADR-6 | Separate Flask routes, pinned service dependencies and images. Chrome exercised both APIs. | Satisfied | — |
| Static hosted UI with configurable HTTPS origins and restricted CORS | §§1a, 2, 7.1–2 | `ui/`, `scripts/deploy_azure.py`, app CORS handlers | `azure-and-public-http.json` and `browser-functional.json` verify the served config, both APIs, allowed preflight, and absence of an allow-origin header for another origin. | Satisfied | — |
| Local UI served from a stock web-server image | §§1a, 1c | `docker-compose.yml`, `ui/nginx.conf` | Stock `nginx:alpine` with read-only asset and proxy mounts. Compose kept Nginx running while both backends were recreated, then served both APIs. Chrome verified the dashboard and Bills. | Satisfied | — |
| One database and one restricted login per service. SQL Server locally and Azure SQL in production | §§1a, 2, 7.3 | `db/init.sql`, `db/init.py`, `db/azure_init.py`, service adapters | Step 24 verified independent logins, cross-database denial with 18456 and encrypted sessions. Compose verifies independent service behavior. | Satisfied | — |
| Database URL contract and environment-configured service discovery | §§1a, 7.7, 8a | Compose, URL settings helper, adapters, `system.yaml`, deployment script | Local services use separate restricted `DATABASE_URL` values, tested with reserved characters. Azure still uses two TLS-validated secret references. Budget locates Bills through `BILLS_URL`. | Satisfied | — |
| Domain table ownership, in-domain keys, no cross-database joins | §§1a, 2 | Both migration directories, ADRs 6–7 | [Schema diagrams](assignment-2-diagrams.md) reflect same-domain foreign keys and the HTTP seam. | Satisfied | — |
| Move Assignment 1 data and seed data with the tables | §§2, 6 ADR-7 | `db/import_sqlite.py`, `scripts/create_demo_sqlite.py`, root `database.py` | Found two local SQLite files and verified the current source in a disposable local SQL Server. Preview, repeat, conflict rejection and rollback are covered. Reused the original idempotent demo seed. | Satisfied | Run the explicit importer if historical data is needed in persistent local SQL. Keep personal data outside Azure. |
| Both domains work through UI, server-side cross-seam flow | §3 | Budget summary and analysis routes, Bills list and due routes | Chrome verified UI operations and a new Bills record raised the Budget cross-seam total from 45.50 to 58.00. | Satisfied | — |
| Timeouts and designed partial failure | §§1b, 3, 5 | Budget HTTP client, UI error handling, `scripts/check_compose.py` | 2-second connect and 5-second read timeouts. `partial-failure-compose.json` records summary 503, Budget health 200 and envelope creation 201 with Bills stopped. | Satisfied | — |
| Self-contained health and request logs | §3 | Both `app.py` files and Dockerfiles | HTTP 200 and exact live SHA, rollback-safe write-permission checks, contract tests for 503 and one stdout request log with method, path, status and duration. | Satisfied | — |
| Domain Dockerfiles, pinned dependencies, explicit copies and non-root applications | §§1a–b | Service Dockerfiles and requirements | Both domain Dockerfiles specify non-root users and explicit source copies. CI builds both and the local helper images. Seven Budget and six Bills direct dependencies. | Satisfied | — |
| Clean startup, persistent local storage and idempotent initialization | §§1a, 2, 4 | `.env.example`, Compose, `db/init.py`, `db/init.sql`, README | CI validates the normal Compose file and runs all images with disposable local credentials and empty isolated SQL storage. Developer supplies ignored local credentials before startup. | Satisfied | — |
| Ordered versioned startup migrations, exactly-once state, rollback and forward repair | §§4.1–2, 4.4–5, 6 | `db/migrate.py`, `db/start_service.py`, SQL files, ADR-7 | Database lock and transactional history. Local rerun and rollback evidence. Azure startup log and unchanged original history timestamp. | Satisfied | — |
| Change populated table in place, preserve rows and capture Azure proof | §§4.3, 4.6 | Bills `002_frequency_due_day.sql` | `sql-before.json`, `sql-after.json`, `migration-comparison.json`, `bills-startup-migration.log` show the trusted check changed and both fixture rows remained equal. | Satisfied | Include the preserved proof in the report. |
| Push and PR CI installs, lints, tests, validates specs, gates coverage and builds every image | §5 | `ci.yml`, `cd.yml`, `scripts/` | Feature and pull-request CI passed. Main calls the same CI before publication. 186 tests at the deployed SHA and 189 at the Step 31 checkpoint. Coverage remains 99.00% Budget and 91.78% Bills. CI Compose stays local. | Satisfied | — |
| Main-only same-SHA deploy, public GHCR, static upload and bounded health | §§1b, 5, 7.1 | `cd.yml`, `ci.yml`, `scripts/deploy_azure.py` | [Successful CD](https://github.com/Harim2006/finance_tracker/actions/runs/46303162433), `ghcr-public-manifests.json`, `successful-cd-selected.log`. Both public exact SHA manifests verified. | Satisfied | Rerun through the final main merge. |
| Secret handling, main-only OIDC and scoped deployment identity | §§1a, 5, 7, guide steps 6–7 | Workflow permissions, existing identity, Actions secrets, ACA references | Successful OIDC step and public rollout readback. Redacted Gitleaks scan, secret references and no credentials in evidence. | Satisfied | Follow §5 incident procedure if a genuine leak is found. |
| Unit tests and live cross-service integration | §5 | Service/contract tests and Compose check | CI crossed the real HTTP seam with containerized SQL, then demonstrated its failure behavior. | Satisfied | — |
| Allowed Azure inventory, names and pay-per-use compute | §§1a, 1c, 7 | README setup, `system.yaml`, Azure RG | One assignment group, existing Express Consumption environment with two apps, one SQL server with two app databases, one storage account, identity and workspace. Azure spending limit On. | Satisfied | Keep the system reachable through grading. |
| Exact SQL free offer and 32 GB cap | §§7.3, 7.6 | README SQL checkpoint, ADR-8 | One free slot reported. Austria East free request failed with `ProvisioningDisabled`. Three other advertised regions rejected server creation for the subscription. Both deployed databases are standard Gen5 serverless, 2 GiB maximum with 60-minute pause and locally redundant backups. | Unsatisfied | Disclose the deviation. Professor approval for it remains unrecorded. |
| Azure scale-to-zero, one maximum replica, bounded startup and recovery behavior | §§7.4–5 | Deployment script, startup runner, UI retry | Both apps reached zero and Chrome recovered in 7.75 s. SQL retry backoff has regression coverage. Step 31 Azure control-plane metadata returned Online for both SQL databases, so a live pause/resume test was deferred. | Partially satisfied | Capture a single end-to-end SQL resume when the databases are naturally paused. |
| Professor Reader at the assignment group only | §7 and guide step 9 | Azure IAM and README | Step 30 resolved both Entra users and verified one exact-resource-group Reader result each. | Satisfied | — |
| Reachable until grades are published | §7.8 | Live Storage site and Container Apps | Reachability verified at rollout and the static config at the audit. | Unverified | Keep services and student credit available through grading. |

## Documentation, process and submission

| Requirement | Assignment | Implementation | Supporting evidence | Status | Remaining action |
|---|---|---|---|---|---|
| OpenAPI 3 endpoints and seam contracts, manifest matches code and deployment | §§1a, 5, 8a | Both OpenAPI files, `system.yaml`, `system.schema.json` | Both validators and route/response contract tests pass. Manifest records service variables, ports, seam and Azure names. Hosted endpoints are listed in OpenAPI. | Satisfied | — |
| README local/full and single-service setup, tests, rollout and reproducible Azure setup | §8b, guide steps 2–7 | README | Local and single-service commands, secret-safe infrastructure commands, current live endpoints and SQL deviation. | Satisfied | Refresh the SHA and CD link if the final rollout differs. |
| Five ADRs 6–10, prior ADRs preserved, decisions and recovery | §§1b, 6 | ADR 1–10 | Exact numbering and preserved legacy entries. New entries cover seam, data, serverless, CI and excluded dedicated capacity. | Satisfied | — |
| Genuine Git history and PR flow | §§6, 9 | Assignment 1 tag, branch history, PRs #1 and #2 | 25 non-merge commits before this audit across five author dates. Both main changes went through green PR CI. Student reports flexibility on commit-day and ADR-date distribution. | Satisfied | Use the existing history. The printed timing targets were not independently waived in writing within this evidence bundle. |
| Architecture before/after, deployment and database diagrams | §8b | `docs/assignment-2-diagrams.md` | Diagram sources tied to the A1 tag, deployed resources and SQL files. | Satisfied | Render or include them in the report. |
| Migration, partial-failure, successful and genuinely failed deployment evidence | §8b | Step29Evidence index | SQL and logs, real 503/200/201 responses, hosted screenshots, both GitHub Actions links and the Express recovery. | Satisfied | Include selected evidence in the report. |
| AI usage file and syllabus disclosure, including infrastructure explanation | §§6, 8b | `AI_USAGE.md` | File preserved for joint review. | Partially satisfied | Review completeness and add this milestone's AI assistance in the separate disclosure step. |
| Four-to-five-page report, repository and live URLs, final full SHA and pushed tag | §§8b, 9 | Evidence bundle, README and repository | Technical evidence is ready. Final report and submission tag are pending. | Unsatisfied | Prepare the report, finalize disclosure, merge through PR and verify CD. Tag that deployed SHA `submission` and submit matching URLs and SHA. |
| Written comprehension check | §9 and rubric | Student assessment | This audit does not verify attendance. | Unverified | Attend the written check. |

## Rubric cross-reference

| Grading criterion | Weight | Audit result |
|---|---:|---|
| Split and working system | 20% | Separate working domains and databases, verified HTTP seam, bounded calls and partial failure. |
| Containers and migrations | 15% | Stock Nginx, isolated Compose, local SQLite import and data-preserving Azure migration verified. |
| CI/CD and deployment | 20% | Both CI gates and live CD verified. Standard paid serverless deviates from the free offer, and SQL pause/resume evidence is absent. |
| Testing and observability | 10% | Unit, contract and cross-service tests, live health and request logs. |
| Documentation and report | 10% | Specifications, diagrams, setup and evidence ready. Final report remains pending. |
| Process evidence | 25% | ADRs and PR history verified. Final AI review remains pending. Genuine dates retained under the reported timing flexibility. |
| Written comprehension and leaked credential cap | Multiplier and cap | Assessment is pending. Credential scanning found no leaks within the inspected repository history and evidence. |
