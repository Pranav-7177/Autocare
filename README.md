# AutoCare – Vehicle Service Centre Job Card & Parts Manager

![Python](https://img.shields.io/badge/Python-3.11%2B%20%7C%203.14-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68.0-FF4B4B?logo=streamlit&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-19%20%7C%20Psycopg2-336791?logo=postgresql&logoColor=white)
![Analytics](https://img.shields.io/badge/Data%20%26%20Charts-NumPy%20%7C%20Pandas%20%7C%20Matplotlib-10B981)
![License](https://img.shields.io/badge/License-Not%20Specified-64748B)

**AutoCare** is a full-stack vehicle service centre operations management system built with **Python**, **Streamlit**, and **PostgreSQL**. It replaces fragmented paper job cards, manual spare-parts registers, ad-hoc repair estimates, and disconnected billing spreadsheets with a unified, database-backed web application.

---

## Table of Contents

- [1. Project Introduction](#1-project-introduction)
- [2. Project Overview](#2-project-overview)
- [3. Key Features](#3-key-features)
- [4. Technology Stack](#4-technology-stack)
- [5. System Architecture](#5-system-architecture)
- [6. Project Folder Structure](#6-project-folder-structure)
- [7. Database Design](#7-database-design)
- [8. Installation and Setup (Windows PowerShell)](#8-installation-and-setup-windows-powershell)
- [9. Environment Configuration](#9-environment-configuration)
- [10. Running the Application](#10-running-the-application)
- [11. Login Information](#11-login-information)
- [12. Testing](#12-testing)
- [13. Complete Service Workflow](#13-complete-service-workflow)
- [14. Security](#14-security)
- [15. Known Limitations](#15-known-limitations)
- [16. Future Enhancements](#16-future-enhancements)
- [17. Team Contributions](#17-team-contributions)
- [18. License](#18-license)

---

## 1. Project Introduction

Independent and mid-sized vehicle service centres frequently manage customer intake, mechanic scheduling, inspection notes, repair estimates, spare parts stock, and customer invoicing manually or across separate tools. This often leads to:

- Lost or incomplete job card histories for returning vehicles
- Unrecorded spare parts usage causing stock mismatches
- Verbal or untracked repair estimate approvals
- Calculation errors across labour, parts, taxes, discounts, and partial payments
- Limited visibility into workshop revenue, mechanic workload, and low-stock parts

**AutoCare** addresses these challenges by enforcing a structured, relational PostgreSQL data model paired with a modular Streamlit frontend and a dedicated Python service layer.

---

## 2. Project Overview

AutoCare coordinates every stage of a vehicle's visit—from check-in to final payment and historical lookup—while enforcing role-based access control:

| Role | Access Scope | Typical Users |
|---|---|---|
| **`ADMIN`** | Full access to all 13 application pages, including **User Management** (`Dashboard`, operational modules, financial reports, user provisioning, role changes, password resets, activation/deactivation). | Workshop Owner / Service Centre Manager |
| **`STAFF`** | Access to all 12 operational pages (`Dashboard`, `Customers`, `Vehicles`, `Job Cards`, `Mechanics`, `Assignments`, `Inspections`, `Estimates`, `Inventory`, `Billing & Invoices`, `Service History`, `Reports`). Restricted from **User Management**. | Service Advisors / Front-Desk Coordinators |

---

## 3. Key Features

### Operational Modules
1. **Authentication & User Management** (`frontend/pages/login.py`, `frontend/pages/users.py`)
   - Session-gated sign-in, sidebar account card, self-service password change, and logout.
   - `ADMIN`-only user creation, editing (`full_name`, `email`, `role`, `is_active`), password resets, account activation/deactivation, and deletion with safeguards preventing an admin from deleting or deactivating their own active session.
2. **Dashboard** (`frontend/pages/dashboard.py`)
   - 8 interactive KPI cards (Total Customers, Total Vehicles, Total Mechanics, Active Jobs, Total Spare Parts, Total Invoices, Total Revenue in `₹`, Low Stock Alerts) with quick navigation actions.
   - Interactive status/category filters, NumPy statistical summaries, and light-themed Matplotlib visualizations.
3. **Customer Management** (`frontend/pages/customers.py`)
   - Register, view, search, filter by city, sort, update, and delete vehicle owners with profile detail cards.
4. **Vehicle Management** (`frontend/pages/vehicles.py`)
   - Vehicle CRUD linked to customers (`registration_number`, `make`, `model`, `manufacturing_year`, `fuel_type`, `color`, `chassis_number`), fuel-type filtering, search, and embedded vehicle service history.
5. **Job Cards** (`frontend/pages/job_cards.py`)
   - Create unique job cards (`JC-*`), track status transitions (`OPEN`, `INSPECTION`, `ESTIMATE_PENDING`, `AWAITING_APPROVAL`, `APPROVED`, `WAITING_FOR_PARTS`, `IN_PROGRESS`, `COMPLETED`, `CLOSED`, `CANCELLED`), edit details, filter by status, and record spare parts used.
6. **Mechanic Management** (`frontend/pages/mechanics.py`)
   - Manage workshop technicians, specializations, experience years, availability status badges, and mechanic profiles.
7. **Job Assignments** (`frontend/pages/assignments.py`)
   - Assign mechanics to job cards, track assignment states (`ASSIGNED`, `IN_PROGRESS`, `COMPLETED`, `CANCELLED`), and update remarks.
8. **Vehicle Inspections** (`frontend/pages/inspections.py`)
   - Record subsystem conditions (`Engine`, `Brake`, `Tyre`, `Battery`, `Oil`, `Electrical`), additional findings, recommended repairs, and formatted inspection reports.
9. **Repair Estimates** (`frontend/pages/estimates.py`)
   - Prepare itemized estimates (`EST-*`) across labour, parts, other charges, and tax; automatically calculate totals; update statuses (`DRAFT`, `SENT`, `APPROVED`, `REJECTED`, `REVISED`).
10. **Customer Approvals** (`frontend/pages/estimates.py`, `services/approval_service.py`)
    - Record formal `APPROVED` or `REJECTED` customer decisions with approved amounts and remarks, automatically synchronizing `repair_estimates.estimate_status`.
11. **Spare Parts & Inventory** (`frontend/pages/inventory.py`)
    - Spare parts CRUD, category filtering, NumPy-powered inventory valuation KPIs, low-stock alerts (`stock_quantity <= minimum_stock`), stock distribution chart, and manual stock movements (`IN`, `OUT`, `ADJUSTMENT`).
12. **Parts Usage & Automatic Stock Deduction** (`frontend/pages/job_cards.py`, `database/schema.sql`)
    - Record parts consumed on a job card; PostgreSQL trigger `trg_deduct_used_part_stock` atomically deducts `parts.stock_quantity`, blocks insufficient-stock inserts, and logs an `'OUT'` entry in `stock_movements`.
13. **Invoices** (`frontend/pages/billing.py`, `services/billing_service.py`)
    - Create invoices (`INV-*`) with automatic cost prefill from approved estimates and recorded job parts; search by Job ID; update cost components; view clean itemized breakdowns (`₹`); open HTML print preview; download PDF invoices generated via Pillow.
14. **Payments** (`frontend/pages/billing.py`, `services/billing_service.py`)
    - Record full or partial payments (`CASH`, `UPI`, `CARD`, `BANK_TRANSFER`, `OTHER`), view all or invoice-specific payments, update payment statuses (`SUCCESS`, `PENDING`, `FAILED`, `REFUNDED`), and automatically recalculate invoice `payment_status` (`UNPAID`, `PARTIALLY_PAID`, `PAID`, `REFUNDED`).
15. **Service History** (`frontend/pages/service_history.py`, `services/service_history_service.py`)
    - Unified lookup across three perspectives: Vehicle Service History, Customer Service History, and Full Job Card Timeline (job card, inspection notes, mechanic assignments, spare parts used, and invoice/billing history).
16. **Reports & Analytics** (`frontend/pages/reports.py`, `services/reports_service.py`)
    - Seven analytics tabs: **Job Status**, **Revenue** (custom date range + overall stats), **Mechanic Performance**, **Inventory & Parts**, **Popular Services**, **Customers**, and **Monthly Revenue**, combining SQL aggregations, Pandas tables, NumPy statistics, and Matplotlib charts.

---

## 4. Technology Stack

| Layer / Purpose | Technology / Package | Version (`requirements.txt`) | Actual Usage in AutoCare |
|---|---|---|---|
| **Language** | Python | Python 3.11+ / 3.14 | Application logic, frontend, services, tests |
| **Web UI Framework** | Streamlit | `1.68.0` | Multi-page `st.navigation()` UI, light theme, forms, tabs, KPI layouts |
| **Relational Database** | PostgreSQL + `psycopg2-binary` | `2.9.13` | Persistent ACID storage across 14 tables, triggers, FKs, and pooled connections |
| **Tabular Processing** | Pandas | `3.1.2` | Clean formatted dataframes, search, sorting, filtering, parts aggregation |
| **Numerical Analytics** | NumPy | `2.5.5` | Revenue trends, averages, service performance, and inventory valuation metrics |
| **Visualizations** | Matplotlib | `3.11.2` | Light-themed monthly revenue, job status, inventory, service category, and consumption charts |
| **Imaging & PDF Export** | Pillow (`PIL`) | `13.0.0` | Window/browser favicon loading (`logo.png`) and itemized PDF invoice rendering |
| **Security & Auth** | Python stdlib (`hashlib`, `hmac`, `secrets`) | Built-in | PBKDF2-HMAC-SHA256 password hashing (260,000 iterations) & timing-safe digest verification |

---

## 5. System Architecture

AutoCare follows a clean 4-layer architecture keeping presentation, business rules, connection management, and persistence strictly separated:

1. **Frontend Layer (`frontend/`):** Modular Streamlit entrypoint (`frontend/app.py`) configures page branding, loads light-theme styles (`frontend/assets/styles.css` + `.streamlit/config.toml`), verifies DB health, enforces authentication and `ADMIN`/`STAFF` routing, and delegates rendering to `pages/*.py` and reusable `components/*.py` widgets.
2. **Backend Service Layer (`services/`):** Encapsulates input validation, ID checks, transaction handling, SQL queries, and domain rules across 14 cohesive service modules.
3. **Database Connectivity Layer (`database/db_connection.py`):** Loads configuration safely from environment variables / `.env`, manages a thread-safe `psycopg2.pool.ThreadedConnectionPool` (`1–10` connections), and classifies DB outage/auth failures without exposing credentials.
4. **PostgreSQL Layer (`database/schema.sql`):** Stores normalized relational records across 14 tables, enforces integrity constraints, runs trigger `trg_deduct_used_part_stock`, and indexes high-frequency lookup columns.

```mermaid
flowchart LR
    User["Workshop User (ADMIN / STAFF)"] --> UI["Streamlit Frontend - frontend/app.py"]
    UI --> Helper["Formatting, Stats and Charts - Pandas, NumPy, Matplotlib, Pillow"]
    UI --> Services["Backend Service Layer - services/ and utils/auth.py"]
    Services --> Pool["Connection Pool and Config - database/db_connection.py"]
    Pool --> DB[("PostgreSQL autocare_db - 14 Tables, 1 Trigger, 14 Indexes")]
```

---

## 6. Project Folder Structure

```text
Autocare/
├── .streamlit/
│   └── config.toml                     # Streamlit light theme settings
├── database/
│   ├── db_connection.py                # ThreadedConnectionPool, .env loader & health check
│   ├── schema.sql                      # 14 tables, trigger function & 14 indexes
│   └── seed_data.py                    # Idempotent initial demo/user seed script
├── frontend/
│   ├── __init__.py
│   ├── app.py                          # Central Streamlit entrypoint & st.navigation() router
│   ├── config.py                       # App constants, dropdown lists & CSS loader
│   ├── assets/
│   │   ├── logo.png                    # Application & favicon logo
│   │   └── styles.css                  # Light-theme CSS for cards, badges, buttons & tables
│   ├── components/
│   │   ├── __init__.py
│   │   ├── cards.py                    # Modern gradient KPI grid & detail cards
│   │   ├── charts.py                   # Light-themed Matplotlib chart components
│   │   ├── navbar.py                   # Page title, subtitle & breadcrumb header
│   │   ├── notifications.py            # Status badges & success/info/warning/error alerts
│   │   ├── sidebar.py                  # Sidebar branding, navigation, user menu & DB health
│   │   └── tables.py                   # Searchable & sortable Pandas table wrappers
│   ├── pages/
│   │   ├── __init__.py
│   │   ├── assignments.py              # Mechanic assignment management
│   │   ├── billing.py                  # Invoices, itemized view, print preview, PDF & Payments
│   │   ├── customers.py                # Customer directory & CRUD
│   │   ├── dashboard.py                # Main workshop KPIs, filters & charts
│   │   ├── estimates.py                # Repair estimates & customer approvals
│   │   ├── inspections.py              # Vehicle inspection reports
│   │   ├── inventory.py                # Spare parts CRUD, low-stock alerts & stock movements
│   │   ├── job_cards.py                # Job card lifecycle & spare parts usage
│   │   ├── login.py                    # Authentication gate
│   │   ├── mechanics.py                # Mechanic profiles & availability
│   │   ├── reports.py                  # 7 analytics & reporting tabs
│   │   ├── service_history.py          # Vehicle, customer & job history timeline
│   │   ├── users.py                    # ADMIN-only user management
│   │   └── vehicles.py                 # Vehicle directory, CRUD & history
│   └── utils/
│       ├── __init__.py
│       ├── helpers.py                  # Currency (₹), date/datetime formatters, NumPy stats, PDF export
│       ├── session.py                  # Session state & DB health caching
│       └── validators.py               # Password match & confirmation helpers
├── services/
│   ├── approval_service.py             # Customer approval persistence & estimate sync
│   ├── auth_service.py                 # Authentication & password change logic
│   ├── billing_service.py              # Invoices & payment status recalculation
│   ├── customer_service.py             # Customer CRUD & search
│   ├── estimate_service.py             # Repair estimate CRUD & cost totals
│   ├── inspection_service.py           # Vehicle inspection CRUD
│   ├── inventory_service.py            # Parts CRUD, stock updates & job parts usage
│   ├── job_service.py                  # Job card creation, edits & workflow statuses
│   ├── mechanic_assignment_service.py  # Mechanic assignment CRUD & status updates
│   ├── mechanic_service.py             # Mechanic CRUD
│   ├── reports_service.py              # Dashboard summary & analytical SQL queries
│   ├── service_history_service.py      # Multi-table service history queries
│   ├── user_service.py                 # User provisioning, role/status updates & resets
│   └── vehicle_service.py              # Vehicle CRUD & validation
├── tests/                              # Database, auth & backend service test scripts
├── utils/
│   └── auth.py                         # PBKDF2-HMAC-SHA256 hashing & RBAC helpers
├── .env.example                        # Environment configuration template
├── .gitignore                          # Excludes .env, .venv/, and __pycache__/
├── requirements.txt                    # Pinned Python dependencies
└── README.md                           # Project documentation
```

*(Note: Root legacy `app.py` and empty placeholder helper files in `utils/` and `tests/test_customer.py` remain from pre-refactoring milestones; the active application entrypoint is `frontend/app.py`.)*

---

## 7. Database Design

Defined in `database/schema.sql`, PostgreSQL stores workshop operations across **14 normalized tables**, **1 automated trigger**, and **14 indexes**.

### Tables Overview

| # | Table | Primary Key | Key Relationships & Integrity Rules |
|---|---|---|---|
| 1 | `users` | `user_id` | Unique `username` and `email`; `role IN ('ADMIN', 'STAFF')`; `is_active` flag |
| 2 | `customers` | `customer_id` | Referenced by `vehicles(customer_id) ON DELETE RESTRICT` |
| 3 | `vehicles` | `vehicle_id` | `customer_id -> customers(customer_id) ON DELETE RESTRICT`; unique `registration_number` and `chassis_number`; validated `fuel_type` |
| 4 | `mechanics` | `mechanic_id` | Optional unique `user_id -> users(user_id) ON DELETE SET NULL`; `experience_years >= 0` |
| 5 | `job_cards` | `job_id` | `vehicle_id -> vehicles(vehicle_id) ON DELETE RESTRICT`; `created_by -> users(user_id) ON DELETE SET NULL`; unique `job_number`; 10 valid `job_status` states |
| 6 | `inspections` | `inspection_id` | `job_id -> job_cards(job_id) ON DELETE CASCADE`; `inspected_by -> mechanics(mechanic_id) ON DELETE SET NULL` |
| 7 | `repair_estimates` | `estimate_id` | `job_id -> job_cards(job_id) ON DELETE CASCADE`; unique `estimate_number`; non-negative cost & tax checks |
| 8 | `approvals` | `approval_id` | `estimate_id -> repair_estimates(estimate_id) ON DELETE RESTRICT`; `decision IN ('APPROVED', 'REJECTED')` |
| 9 | `job_assignments` | `assignment_id` | `job_id -> job_cards(job_id) ON DELETE CASCADE`; `mechanic_id -> mechanics(mechanic_id) ON DELETE RESTRICT`; `assigned_by -> users(user_id) ON DELETE SET NULL` |
| 10 | `parts` | `part_id` | Unique `part_code`; non-negative `unit_price`, `stock_quantity`, and `minimum_stock` |
| 11 | `parts_used` | `usage_id` | `job_id -> job_cards(job_id) ON DELETE RESTRICT`; `part_id -> parts(part_id) ON DELETE RESTRICT`; `quantity > 0` |
| 12 | `stock_movements` | `movement_id` | `part_id -> parts(part_id) ON DELETE RESTRICT`; `performed_by -> users(user_id) ON DELETE SET NULL`; `movement_type IN ('IN', 'OUT', 'ADJUSTMENT')` |
| 13 | `invoices` | `invoice_id` | Unique `job_id -> job_cards(job_id) ON DELETE RESTRICT`; unique `invoice_number`; non-negative cost/discount/tax/total checks |
| 14 | `payments` | `payment_id` | `invoice_id -> invoices(invoice_id) ON DELETE RESTRICT`; `received_by -> users(user_id) ON DELETE SET NULL`; `amount > 0` |

### Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ JOB_CARDS : creates
    USERS ||--o| MECHANICS : links_to
    USERS ||--o{ JOB_ASSIGNMENTS : assigns
    USERS ||--o{ STOCK_MOVEMENTS : performs
    USERS ||--o{ PAYMENTS : receives
    CUSTOMERS ||--o{ VEHICLES : owns
    VEHICLES ||--o{ JOB_CARDS : undergoes
    JOB_CARDS ||--o{ INSPECTIONS : has
    MECHANICS ||--o{ INSPECTIONS : conducts
    JOB_CARDS ||--o{ JOB_ASSIGNMENTS : assigned_via
    MECHANICS ||--o{ JOB_ASSIGNMENTS : assigned_to
    JOB_CARDS ||--o{ REPAIR_ESTIMATES : quoted_by
    REPAIR_ESTIMATES ||--o{ APPROVALS : receives
    JOB_CARDS ||--o{ PARTS_USED : consumes
    PARTS ||--o{ PARTS_USED : used_in
    PARTS ||--o{ STOCK_MOVEMENTS : tracks
    JOB_CARDS ||--o| INVOICES : billed_by
    INVOICES ||--o{ PAYMENTS : settled_by
```

### Automated Trigger & Stock Management Logic
- **Automatic Trigger (`trg_deduct_used_part_stock` / `deduct_used_part_stock()`):** Fires `AFTER INSERT ON parts_used`. Atomically verifies `stock_quantity >= NEW.quantity` on `parts`, subtracts the used quantity, raises a PostgreSQL exception if stock is insufficient, and inserts a corresponding `'OUT'` audit record (`reference_type = 'PART_USAGE'`) into `stock_movements`.
- **Service-Level Locking:** `inventory_service.py` uses `SELECT ... FOR UPDATE` when issuing parts (`add_part_to_job`) and updating stock quantities (`update_stock_quantity`) to prevent race conditions.
- **Indexes:** 14 B-tree indexes cover frequent joins and filters (`customers(phone)`, `vehicles(customer_id)`, `job_cards(vehicle_id, job_status, check_in_date)`, `inspections(job_id)`, `repair_estimates(job_id)`, `approvals(estimate_id)`, `job_assignments(mechanic_id)`, `parts(part_name)`, `parts_used(job_id)`, `stock_movements(part_id)`, `invoices(invoice_date)`, `payments(invoice_id)`).

---

## 8. Installation and Setup (Windows PowerShell)

### Prerequisites
- **Python 3.11+** (verified on Python 3.14)
- **PostgreSQL** (local service running on port `5432`, with `psql` CLI available)
- **Git**

### Step-by-Step Setup

1. **Clone the repository**
   ```powershell
   git clone https://github.com/Pranav-7177/Autocare.git
   cd Autocare
   ```

2. **Create and activate a Python virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. **Install dependencies**
   ```powershell
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. **Configure local environment variables**
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `.env` in your editor and replace `AUTOCARE_DB_PASSWORD` (and any other database fields if needed) with your local PostgreSQL settings. See [Environment Configuration](#9-environment-configuration).

5. **Create the PostgreSQL database**
   ```powershell
   psql -U postgres -c "CREATE DATABASE autocare_db;"
   ```

6. **Execute the database schema**
   ```powershell
   psql -U postgres -d autocare_db -f database/schema.sql
   ```

7. **Seed initial users and sample workshop data**
   Set a temporary seed password in your PowerShell session before running `database/seed_data.py`:
   ```powershell
   $env:AUTOCARE_SEED_PASSWORD = "<YOUR_INITIAL_LOGIN_PASSWORD>"
   .\.venv\Scripts\python.exe database/seed_data.py
   Remove-Item Env:AUTOCARE_SEED_PASSWORD
   ```
   This idempotently seeds **2 users** (`admin`, `staff01`), **5 customers**, **5 vehicles**, **3 mechanics**, and **10 spare parts**.

---

## 9. Environment Configuration

`database/db_connection.py` loads settings from `.env` (without overriding already-exported shell environment variables) and applies defaults for non-sensitive connection parameters.

| Variable | Required | Default (`db_connection.py`) | Purpose |
|---|---|---|---|
| `AUTOCARE_DB_HOST` | No | `localhost` | PostgreSQL server hostname |
| `AUTOCARE_DB_PORT` | No | `5432` | PostgreSQL TCP port |
| `AUTOCARE_DB_NAME` | No | `autocare_db` | Target database name |
| `AUTOCARE_DB_USER` | No | `postgres` | PostgreSQL username |
| `AUTOCARE_DB_PASSWORD` | **Yes** | *(none — fails if missing)* | PostgreSQL account password |
| `AUTOCARE_SEED_PASSWORD` | For seeding only | *(none — required by `seed_data.py`)* | Password hashed into seeded `admin` & `staff01` accounts |

Example `.env` structure (use your own local password; never commit `.env`):

```env
AUTOCARE_DB_HOST=localhost
AUTOCARE_DB_PORT=5432
AUTOCARE_DB_NAME=autocare_db
AUTOCARE_DB_USER=postgres
AUTOCARE_DB_PASSWORD=<YOUR_POSTGRESQL_PASSWORD>
```

---

## 10. Running the Application

Start AutoCare from the project root using the virtual environment interpreter:

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

Once started, open the local application URL in your browser:

```text
http://localhost:8501
```

---

## 11. Login Information

When initialized with `database/seed_data.py`, the following accounts are created in the `users` table:

| Username | Role | Full Name | Email | Password Source |
|---|---|---|---|---|
| `admin` | `ADMIN` | AutoCare Administrator | `admin@autocare.local` | Value supplied via `AUTOCARE_SEED_PASSWORD` when running `database/seed_data.py` |
| `staff01` | `STAFF` | Service Staff | `staff@autocare.local` | Value supplied via `AUTOCARE_SEED_PASSWORD` when running `database/seed_data.py` |

> **Security Note:** AutoCare does not embed default plaintext passwords in source code. Both seeded accounts receive the salted PBKDF2-SHA256 hash of whichever value you pass in `AUTOCARE_SEED_PASSWORD` during setup. Once signed in, users can update their own password from the sidebar (**Change Password**), and administrators can create or reset accounts on the **User Management** page.

---

## 12. Testing

### Syntax and Dependency Checks

```powershell
.\.venv\Scripts\python.exe -m compileall -q frontend services database utils
.\.venv\Scripts\python.exe -m pip check
```

### Running the Backend Service Tests

Run the existing self-contained test scripts from the repository root with `PYTHONPATH="."`:

```powershell
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe tests\test_connection.py
.\.venv\Scripts\python.exe tests\test_auth_utils.py
.\.venv\Scripts\python.exe tests\test_db_connectivity.py
.\.venv\Scripts\python.exe tests\test_auth_service.py
.\.venv\Scripts\python.exe tests\test_user_service.py
.\.venv\Scripts\python.exe tests\test_inventory_service.py
.\.venv\Scripts\python.exe tests\test_approval_service.py
.\.venv\Scripts\python.exe tests\test_estimate_service.py
.\.venv\Scripts\python.exe tests\test_reports_service.py
.\.venv\Scripts\python.exe tests\test_billing_service.py
.\.venv\Scripts\python.exe tests\test_service_history_service.py
```

### Recorded QA Verification Result

In the recorded pre-release end-to-end QA pass (covering all 15 application modules + User Management through Streamlit `AppTest`, live PostgreSQL persistence checks, a full 14-step servicing workflow, UI/UX scan across all 13 pages, and the 11 backend test suites above), **102 checks passed and 0 failed**, with zero raw Python object leaks and exact database baseline restoration afterward.

> *Note: This reflects the recorded QA run on the tested snapshot and does not serve as a standing guarantee across future code modifications.*

---

## 13. Complete Service Workflow

AutoCare supports the full workshop servicing lifecycle end-to-end without manual SQL intervention:

```mermaid
flowchart LR
    A["1. Customer"] --> B["2. Vehicle"]
    B --> C["3. Job Card (OPEN)"]
    C --> D["4. Mechanic Assignment"]
    D --> E["5. Inspection"]
    E --> F["6. Repair Estimate"]
    F --> G["7. Customer Approval"]
    G --> H["8. Parts Usage (Trigger Deducts Stock)"]
    H --> I["9. Job Completion (COMPLETED)"]
    I --> J["10. Invoice (Estimate and Parts Prefill)"]
    J --> K["11. Payment (PAID)"]
    K --> L["12. Service History and Analytics"]
```

1. **Customer & Vehicle Registration:** Onboard customer contact info and register the vehicle (`registration_number`, make, model, fuel type).
2. **Job Card Creation:** Open a job card (`JC-*`) with complaint, service type, odometer reading, and expected delivery date.
3. **Mechanic Assignment & Inspection:** Assign a technician and log subsystem condition findings plus recommended repairs.
4. **Repair Estimate & Customer Approval:** Prepare cost breakdowns (`EST-*`) and capture customer `APPROVED`/`REJECTED` decisions.
5. **Parts Usage & Service Completion:** Attach spare parts consumed on the job (triggering atomic stock deduction and audit logging), then transition the job to `COMPLETED`.
6. **Invoicing, Payment & History:** Generate the invoice (`INV-*` prefilled from approved estimate and actual parts used), download PDF / print preview, record full or partial payments until `PAID`, and review the updated customer/vehicle service timeline and analytics.

---

## 14. Security

- **Password Hashing (`utils/auth.py`):** Passwords are stored exclusively as salted `pbkdf2_sha256` digests (`260,000` PBKDF2-HMAC-SHA256 iterations, 16-byte random salt via `secrets.token_hex`) and checked using constant-time `hmac.compare_digest`.
- **Role-Based Access Control (RBAC):** `frontend/app.py` gates unauthenticated sessions behind `login.py`, separates `ADMIN` (13 pages) and `STAFF` (12 pages) routes in `st.navigation()`, and restricts user-management operations to `ADMIN`.
- **Account Status & Admin Safeguards:** Inactive users (`is_active = FALSE`) are blocked at login (`auth_service.py`), and signed-in admins are prevented from deleting, deactivating, or demoting their own account (`frontend/pages/users.py`).
- **Credential & Query Safety:** Database credentials are read from `.env` or environment variables (`.env` is gitignored via `.gitignore`), user-facing DB errors avoid leaking credentials, and all PostgreSQL queries use parameterized placeholders (`%s`) via `psycopg2`.

---

## 15. Known Limitations

- **Update Form Widget State Across Record Switches (Low Priority):** Inside the **Update Inspection** (`frontend/pages/inspections.py`) and **Update Estimate** (`frontend/pages/estimates.py`) tabs, child form widgets do not embed the selected record ID in their widget keys. When multiple records exist and you switch between IDs in the selector, Streamlit may retain cached field state from the previously viewed record until refreshed.
- **Audit-Protected Part Deletion:** Because `database/schema.sql` applies `ON DELETE RESTRICT` on `stock_movements(part_id)` and `parts_used(part_id)`, and `add_part` records an `'INITIAL_STOCK'` movement whenever `stock_quantity > 0`, spare parts with recorded movement or usage history cannot be deleted from the UI (only zero-movement unused parts can be deleted).

---

## 16. Future Enhancements

*(Proposed additions for future versions — not currently implemented)*

- Key child inputs in Update forms by record ID for seamless multi-record switching
- Automated customer notifications (Email / WhatsApp / SMS) for estimate approvals, service completion, and invoices
- GST tax split (`CGST` / `SGST` / `IGST`) and HSN codes per spare part and service item
- Recurring service reminder alerts based on vehicle delivery dates and odometer intervals
- Multi-branch workshop support and automated scheduled PostgreSQL backups

---

## 17. Team Contributions

Repository commit history records contributions from:

| Contributor (Git Handle) | Role / Contribution Area |
|---|---|
| **`Pranav` / `Pranav-7717`** | Repository contributor *(update with specific B.Tech module responsibilities before final submission)* |
| **`Srivani597`** | Repository contributor *(update with specific B.Tech module responsibilities before final submission)* |

*(Add full names, roll numbers, and module breakdowns here before academic submission.)*

---

## 18. License

No `LICENSE` file has been specified in this repository. All rights remain with the project authors unless a license is explicitly added.
