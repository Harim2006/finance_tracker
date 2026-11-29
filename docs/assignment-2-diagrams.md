# Assignment 2 report diagrams

Sources reflect the Assignment 1 tag `assignment1-corrected` and live
Assignment 2 deployment `1042295ba3c7150ded4e44babeb5e5225810d8ac`.

## Assignment 1 monolith

```mermaid
flowchart LR
  B[Browser] -->|Forms and JSON| F["One Flask process (app.py)"]
  F --> T[Server-rendered templates]
  F --> D[Budget domain]
  F --> E[Bills domain]
  F --> A[In-process rule-based analyzer]
  A --> D
  A --> E
  D --> S[(One SQLite file)]
  E --> S
```

Source: root `app.py`, `templates/`, domain modules and `database.py`.
The domain seam was already present inside the process.

## Assignment 2 service architecture

```mermaid
flowchart LR
  U[Browser] -->|HTTPS assets and config.js| W[Azure Storage Static Website]
  U -->|HTTPS JSON| A[Budget Flask API]
  U -->|HTTPS JSON| B[Bills Flask API]
  A -->|"BILLS_URL · GET /bills or /bills/due"| B
  A -->|TLS · budget_user| X[(Budget SQL database)]
  B -->|TLS · bills_user| Y[(Bills SQL database)]
```

Budget uses the Bills response for its dashboard and analyses. Each service
uses its own database and performs its own health check. Locally, Compose
serves the same UI from stock `nginx:alpine` with read-only asset and proxy
configuration mounts, and hosts both databases in one SQL Server container.

## Pipeline and deployed resources

```mermaid
flowchart TB
  P[Feature branch and pull request] --> C[GitHub Actions CI]
  M[Main push after PR merge] --> C
  C -->|Main only after CI passes| G["GHCR finance-budget and finance-bills · exact commit SHA"]
  G --> D[GitHub Actions Azure CD]
  subgraph RG["rg-hssmallela-ieu2024"]
    I["hssmallela-ieu2024-github · user-assigned identity"]
    subgraph CE["hssmallela-ieu2024-env · Austria East · Express Consumption"]
      B["hssmallela-ieu2024-budget · 5001 · 0–1 replicas"]
      L["hssmallela-ieu2024-bills · 5002 · 0–1 replicas"]
    end
    subgraph SQL["hssmallela-ieu2024-sql · Austria East"]
      DB[(hssmallela-ieu2024-budget-db)]
      DL[(hssmallela-ieu2024-bills-db)]
    end
    W["hssmallelaieu2024ui · Storage Static Website · Germany West Central"]
    O["workspace-rghssmallelaieu2024KkRy · Log Analytics"]
  end
  D -->|OIDC from main| I
  I -->|Scoped ARM updates| B
  I -->|Scoped ARM updates| L
  I -->|Entra blob upload after both health checks| W
  B --> DB
  L --> DL
  B -->|HTTPS| L
  B --> O
  L --> O
```

The workflow never receives a subscription-wide deployment role. The
assignment group grants Contributor to the identity, and the storage
account grants Storage Blob Data Contributor. Both apps use 0.25 vCPU
and 0.5 GiB per replica.

## Budget database

```mermaid
erDiagram
  envelopes ||--o{ transactions : records
  envelopes ||--o{ envelope_history : rolls_over
  envelopes ||--o{ category_rules : categorizes
  envelopes {
    int id PK
    nvarchar name UK
    decimal monthly_allocation
    decimal current_balance
    nvarchar overspend_rule
    bit rollover_enabled
    datetime2 created_at
    date last_rollover_date
  }
  transactions {
    int id PK
    int envelope_id FK
    decimal amount
    datetime2 date
    nvarchar description
    nvarchar merchant
    nvarchar category
  }
  envelope_history {
    int id PK
    int envelope_id FK
    char month
    decimal allocated
    decimal spent
    decimal rolled_over
  }
  category_rules {
    int id PK
    int envelope_id FK
    nvarchar merchant_pattern
    int priority
  }
  schema_migrations {
    nvarchar version PK
    datetime2 applied_at
  }
```

Source: `services/budget/migrations/001_initial.sql` and `db/migrate.py`.

## Bills database

```mermaid
erDiagram
  bills ||--o{ bill_payments : schedules
  bills {
    int id PK
    nvarchar name
    decimal amount
    nvarchar frequency
    int due_day
    nvarchar category
    bit auto_pay
    date next_due_date
    datetime2 created_at
    bit active
  }
  bill_payments {
    int id PK
    int bill_id FK
    date due_date
    date paid_date
    decimal amount_paid
    nvarchar status
  }
  schema_migrations {
    nvarchar version PK
    datetime2 applied_at
  }
```

Source: `services/bills/migrations/001_initial.sql`,
`002_frequency_due_day.sql`, and `db/migrate.py`. Migration 002 keeps
the same columns and foreign keys. It updates the due-day check to end at
7 weekly, 14 biweekly, 31 monthly, 90 quarterly, and 365 yearly.
