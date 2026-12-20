# BizOps Platform

A cloud-native Business Management Platform built as a Cloud, DevOps, Platform Engineering, and SRE portfolio project. It provides a secure, containerised REST API for managing customers, products, and orders with JWT authentication, role-based access control (RBAC), structured logging, Alembic schema migrations, and isolated PostgreSQL persistence.

## Technology Stack

| Layer | Technology |
| --- | --- |
| API Framework | FastAPI (`Python 3.12`) |
| ASGI Server | Uvicorn (`uvicorn[standard]`) |
| Database | PostgreSQL 17 |
| ORM & Driver | SQLAlchemy + Psycopg 3 (`psycopg[binary]`) |
| Schema Migrations | Alembic |
| Authentication & Security | PyJWT (JWT bearer tokens) + `pwdlib[argon2]` (Argon2 hashing) |
| Configuration Validation | Pydantic Settings (`pydantic-settings`) |
| Testing | `pytest` + `httpx` (FastAPI `TestClient`) |
| Containerisation | Docker & Docker Compose v2/v5 |

## Application Architecture

The backend follows a modular layered FastAPI structure:

- **Entrypoint & Lifecycle (`backend/app/main.py`):** Configures structured stdout logging, verifies database connectivity on startup via FastAPI `lifespan`, logs every HTTP request (method, path, status, duration), registers API routers, and exposes health endpoints (`/`, `/health`, `/health/database`).
- **API Routers (`backend/app/api/`):**
  - `auth.py` — `/auth/register`, `/auth/login` (OAuth2 form flow), `/auth/me`
  - `customers.py` — CRUD endpoints with soft-delete (`is_active = false`, `admin` only for `DELETE`)
  - `products.py` — Product catalogue with RBAC (`admin` required for create, update, and soft-delete)
  - `orders.py` — Transactional order creation with row locking (`SELECT ... FOR UPDATE`), stock decrement, and validated status transitions (`pending` → `processing` → `shipped` → `delivered` or `cancelled` with stock restoration)
- **Core (`backend/app/core/`):** JWT creation/verification and Argon2 password hashing (`security.py`), FastAPI DB and RBAC dependencies (`dependencies.py`), and logging setup (`logging_config.py`).
- **Data Layer (`backend/app/models/`, `backend/app/schemas/`, `backend/app/database.py`):** SQLAlchemy declarative models, Pydantic request/response schemas, and environment-driven engine/session configuration.

## Project Directory Structure

```text
cloud-project-101/
├── .dockerignore                  # Excludes secrets, .venv, .git, and dev files from Docker builds
├── .env                           # Local runtime secrets (git-ignored, never baked into images)
├── .gitignore                     # Prevents committing .env, .venv, and caches
├── alembic.ini                    # Alembic configuration (points to backend/migrations)
├── docker-compose.yml             # Active Compose file for backend + isolated PostgreSQL
├── README.md                      # Project & operations documentation
└── backend/
    ├── Dockerfile                 # Hardened Python 3.12-slim image definition
    ├── .dockerignore              # Earlier backend-local ignore file (root ignore is used)
    ├── docker.compose.yml         # Misplaced earlier draft (inactive; root docker-compose.yml is used)
    ├── entrypoint.sh              # Runs Alembic migrations, then execs Uvicorn as PID 1
    ├── requirements.txt           # Python dependencies
    ├── app/
    │   ├── database.py            # Pydantic Settings, SQLAlchemy engine, SessionLocal, Base
    │   ├── main.py                # FastAPI app, lifespan checks, request logging, health routes
    │   ├── api/                   # auth.py, customers.py, orders.py, products.py
    │   ├── core/                  # dependencies.py, logging_config.py, security.py
    │   ├── models/                # customer.py, order.py, product.py, user.py
    │   └── schemas/               # Pydantic schemas for request/response validation
    ├── migrations/
    │   ├── env.py                 # Alembic environment importing models and DB URL
    │   └── versions/
    │       ├── 67d2cafc2d7f_baseline_existing_database.py
    │       └── a1b2c3d4e5f6_create_initial_schema.py
    └── tests/                     # 19 automated unit & API integration tests
        ├── test_api_roles.py
        ├── test_auth.py
        ├── test_health.py
        └── test_roles.py
```

## Prerequisites & Docker Installation Requirements

- **Docker Desktop** (for Windows, macOS, or Linux) with **Docker Engine** and **Docker Compose** enabled:
  - Windows: WSL 2 backend enabled and Docker Desktop running before executing Compose commands.
  - Verified with `Docker version 29.10.2` and `Docker Compose version v5.8.1` (Docker Compose v2+ syntax using `docker compose`).
- **Python 3.12** (only needed to run automated tests locally outside Docker using `.venv`).
- At least ~2 GB free disk space for images/volumes and a lightweight dev machine (runs comfortably within 8 GB RAM).

Verify Docker is ready:

```powershell
docker --version
docker compose version
```

## Docker Compose Architecture

The active [docker-compose.yml](docker-compose.yml) runs two isolated services under Compose project `bizops-platform`:

```text
Host Machine (loopback only)
 ├── http://127.0.0.1:8000  ──►  bizops_backend (FastAPI + Python 3.12, non-root appuser)
 │                                      │  Internal Docker network: db:5432
 │                                      ▼
 └── 127.0.0.1:5433         ──►  bizops_database (PostgreSQL 17)
                                        │
                                        ▼
                                 Named Volume: bizops-platform_bizops_postgres_data
```

| Service | Container Name | Image | Host:Container Port | Purpose |
| --- | --- | --- | --- | --- |
| `db` | `bizops_database` | `postgres:17` | `127.0.0.1:5433:5432` | Isolated PostgreSQL 17 database with `pg_isready` health check |
| `backend` | `bizops_backend` | `bizops-backend:latest` | `127.0.0.1:8000:8000` | Hardened FastAPI API server; waits for healthy `db` and runs Alembic on startup |

### Isolation & Loopback Binding

- **Port `5433`:** Mapped on the host to avoid conflicting with a local Windows PostgreSQL instance on port `5432`. Inside the Docker network, the backend connects using hostname `db` and port `5432`.
- **`127.0.0.1` binding:** Host ports bind to loopback only so neither the dev API nor the database is reachable from external machines on the LAN.

## Environment Variable Configuration

Create a `.env` file at the project root before starting Docker Compose. **Never commit `.env` to Git or bake it into a Docker image.**

| Variable | Example Placeholder | Description |
| --- | --- | --- |
| `POSTGRES_HOST` | `localhost` | Host used when running locally outside Docker (Compose overrides this to `db` inside Docker) |
| `POSTGRES_PORT` | `5432` | Port used when running locally outside Docker (Compose overrides this to `5432` internally) |
| `POSTGRES_DB` | `<your_database_name>` | PostgreSQL database name |
| `POSTGRES_USER` | `<your_database_user>` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `<strong_password>` | PostgreSQL password (keep secret) |
| `JWT_SECRET_KEY` | `<long_random_secret>` | Signing key for JWT access tokens (keep secret) |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Lifetime of issued JWT access tokens in minutes |

Validate that Compose parses `.env` and `docker-compose.yml` **without printing secret values**:

```powershell
docker compose config --quiet
```

## Container Security Hardening

Key security controls implemented in `backend/Dockerfile` and `docker-compose.yml`:

- **Non-root execution:** Backend runs as `appuser` (`uid=1000`, `/usr/sbin/nologin`).
- **Root-owned read-only `/app`:** Application code and config are owned by `root:root` (`0644`/`0755`), preventing the runtime process from modifying its own source files.
- **Read-only root filesystem:** `bizops_backend` runs with `read_only: true` and a writable `tmpfs` mount at `/tmp`.
- **Dropped Linux capabilities:** `bizops_backend` runs with `cap_drop: ["ALL"]` (unprivileged port `8000` requires no capabilities).
- **No privilege escalation:** Both `bizops_backend` and `bizops_database` enforce `security_opt: ["no-new-privileges:true"]`.
- **Process limit:** `pids_limit: 100` on `bizops_backend` limits runaway process creation.
- **Secrets hygiene:** `.env` is excluded via both `.gitignore` and root `.dockerignore`, and is injected only at runtime.

## Operating the Project

Run all commands from the project root (`cloud-project-101`).

### Start the Application

```powershell
# Build (when needed) and start both containers in detached mode
docker compose up -d --build
```

- `up` creates the network, volume (if missing), and containers.
- `-d` runs containers in the background.
- `--build` rebuilds `bizops-backend:latest` when `Dockerfile`, `requirements.txt`, or application code changes.

### Check Container Status

```powershell
# Running services, health state, and port mappings
docker compose ps

# Include stopped containers and exit codes
docker compose ps -a
```

Both services should report `(healthy)`.

### View Backend and Database Logs

```powershell
# Combined logs for both services
docker compose logs

# FastAPI backend logs (Alembic migration output, startup checks, HTTP requests)
docker compose logs backend

# PostgreSQL logs
docker compose logs db

# Last 50 lines or follow live output (Ctrl+C to exit)
docker compose logs --tail 50 backend
docker compose logs -f backend
```

### Stop and Restart Containers

```powershell
# Gracefully stop both containers without removing data or volumes
docker compose stop

# Start previously stopped containers using the existing database volume
docker compose start

# Restart running containers (for recovery checks or config reloads)
docker compose restart
```

> **Data Safety Warning:** Never run `docker compose down -v`, `docker volume rm`, or `docker system prune --volumes` unless you intentionally want to delete the Docker PostgreSQL database volume and all its data.

## API Documentation & Health Endpoints

Once `bizops_backend` reports `(healthy)`:

- **Swagger UI (Interactive Docs):** `http://localhost:8000/docs`
- **OpenAPI JSON Schema:** `http://localhost:8000/openapi.json`
- **Root endpoint:** `http://localhost:8000/` (`{"message":"Welcome to BizOps Platform","status":"running"}`)
- **Liveness check:** `http://localhost:8000/health` (`{"status":"healthy"}`)
- **Database connectivity check:** `http://localhost:8000/health/database` (`{"database":"connected"}`)

## Alembic Database Migrations

- Configuration: `alembic.ini` (`script_location = %(here)s/backend/migrations`, `prepend_sys_path = backend`).
- Migration history in `backend/migrations/versions/`:
  - `67d2cafc2d7f_baseline_existing_database.py` — empty baseline stamped on the original Windows PostgreSQL database.
  - `a1b2c3d4e5f6_create_initial_schema.py` — creates `customers`, `products`, `users`, `orders`, and `order_items` (with indexes, foreign keys, and `check_order_item_quantity_positive`) when they do not already exist. Checking table existence via `sa.inspect(bind).get_table_names()` prevents accidentally recreating existing tables.
- On container start, `backend/entrypoint.sh` automatically runs:
  1. `alembic -c /app/alembic.ini upgrade head`
  2. `exec uvicorn app.main:app --host 0.0.0.0 --port 8000` (so `uvicorn` receives `SIGTERM` directly for graceful shutdown).

Useful migration commands against the Docker database:

```powershell
# Check the current applied Alembic revision
docker exec bizops_backend alembic -c /app/alembic.ini current

# View migration history
docker exec bizops_backend alembic -c /app/alembic.ini history

# Manually re-run upgrade head (safe/idempotent when already at head)
docker exec bizops_backend alembic -c /app/alembic.ini upgrade head
```

## Database Persistence

PostgreSQL stores all database files in a Docker-managed named volume:

- **Volume name:** `bizops-platform_bizops_postgres_data`
- **Container mount path:** `/var/lib/postgresql/data`

Because the database directory lives outside the container's writable layer, records persist across `docker compose stop`, `docker compose start`, `docker compose restart`, and container recreations (`docker compose up -d --build`).

Inspect the volume:

```powershell
docker volume ls --filter name=bizops
docker volume inspect bizops-platform_bizops_postgres_data
```

## Automated Testing

Run the 19-test `pytest` suite from the project root using the virtual environment:

```powershell
$env:PYTHONPATH = "backend"
.\.venv\Scripts\pytest.exe backend\tests -v
```

Coverage includes:
- `test_health.py` — `/`, `/health`, and `/health/database`
- `test_auth.py` — missing/invalid JWT rejection (`401`) on protected endpoints and valid token acceptance on `/auth/me`
- `test_roles.py` — unit tests for `require_role`
- `test_api_roles.py` — RBAC enforcement on `/products/` and `/customers/`

> **Note:** `test_auth_me_accepts_valid_token` expects a user with `id=1` and email `admin@bizops.com` in whichever database `.env` targets.

## Troubleshooting Common Docker Issues

| Symptom | Check / Command | Resolution |
| --- | --- | --- |
| `docker compose` fails to connect | Check Docker Desktop status | Start Docker Desktop and ensure WSL 2 / Docker Engine is running |
| Port `5433` or `8000` already in use | `docker ps` / `netstat -ano \| findstr :8000` | Stop the conflicting process or adjust the host port in `docker-compose.yml` |
| Missing or invalid `.env` variable | `docker compose config --quiet` | Verify all 8 required variable names exist in root `.env` |
| `bizops_backend` stuck waiting on `db` | `docker compose logs db` | Confirm `pg_isready` passes: `docker exec bizops_database sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'` |
| Backend exits on startup | `docker compose logs --tail 50 backend` | Look for Alembic errors, missing imports, or read-only filesystem write errors |
| Entrypoint error `no such file or directory` | Line endings (CRLF vs LF) | Rebuild with `docker compose build backend`; Dockerfile runs `sed -i 's/\r$//' /app/entrypoint.sh` |
| Verify API ↔ DB connectivity | `Invoke-RestMethod http://localhost:8000/health/database` | Should return `{"database":"connected"}` |

## CI/CD Pipeline (GitHub Actions)

Every `push` or `pull_request` targeting `master` (or manual `workflow_dispatch`) triggers the automated CI/CD workflow in [.github/workflows/ci.yml](.github/workflows/ci.yml).

### CI/CD Architecture

```mermaid
flowchart LR
    A["Push / PR to master"] --> B["Job 1: test\n(Python 3.12 + PostgreSQL 17\nAlembic + 19 pytest tests)"]
    B --> C["Job 2: dependency-scan\n(pip-audit on requirements.txt)"]
    B --> D["Job 3: docker\n(Buildx build + hygiene check\n+ Trivy image scan)"]
    C --> E["Job 4: publish\n(Push to GHCR on master only)"]
    D --> E
```

### Pipeline Stages

| Job | Permissions | Steps Performed |
| --- | --- | --- |
| `test` | `contents: read` | Checkout code → Set up Python 3.12 with pip cache → Start `postgres:17` service → Install `backend/requirements.txt` → Run `alembic upgrade head` → Seed CI-only test user (`id=1`, placeholder hash) → Run `pytest backend/tests -v` (19 tests) |
| `dependency-scan` | `contents: read` | Run `pip-audit` against `backend/requirements.txt` → Write summary table to Job Summary → Upload `pip-audit-report.json` artifact (14-day retention) |
| `docker` | `contents: read` | Set up Docker Buildx → Build `backend/Dockerfile` (`context: .`, no secrets) → Verify non-root UID and absence of `/app/.env` → Scan image with `aquasecurity/trivy-action@v0.36.0` (`CRITICAL,HIGH,MEDIUM,LOW`) → Write severity table to Job Summary → Upload `trivy-image-report.json` artifact |
| `publish` | `contents: read`, `packages: write` | Runs **only on `push` to `master`** after tests and scans finish → Logs into `ghcr.io` with `secrets.GITHUB_TOKEN` → Tags (`master`, `sha-<short>`, `latest`) and pushes `ghcr.io/<owner>/bizops-backend` |

### Least-Privilege Permissions & Secrets

- Default workflow permissions are explicitly restricted to `contents: read`.
- Only the `publish` job requests `packages: write`, and it is blocked on pull requests so untrusted forks cannot publish images.
- No `.env` file or production credentials are stored in GitHub Secrets or embedded in Docker images. The `test` job uses ephemeral CI-only database/JWT values scoped to the temporary runner service container.
- Future deployment secrets (AWS OIDC role ARN, target region, ECR/RDS identifiers) should be added only when Step 7/8 deployment begins.

### Container Registry (GHCR)

- Image path: `ghcr.io/preshyx/bizops-backend`
- Tags generated on `master`: `:master`, `:sha-<commit>`, `:latest`
- Pull manually (once published and if package visibility allows):

```powershell
docker pull ghcr.io/preshyx/bizops-backend:latest
```

### Vulnerability Scanning

- **Python dependencies (`pip-audit`):** Reports known advisories against `backend/requirements.txt` without blindly auto-upgrading packages. Findings appear as a table in the GitHub Actions **Summary** tab and as a downloadable JSON artifact (`pip-audit-report`).
- **Docker image (`Trivy`):** Uses `aquasecurity/trivy-action@v0.36.0` (post-March 2026 hardened release) to scan OS packages and Python libraries for `CRITICAL`, `HIGH`, `MEDIUM`, and `LOW` CVEs. Findings appear in the step logs, Job Summary severity table, and `trivy-image-report` artifact.

### Git Workflow

1. Create a feature branch or make focused edits locally.
2. Run local validation (`docker compose config --quiet` and `pytest backend\tests -v`).
3. Confirm `.env` and Terraform state files are ignored (`git status`).
4. Commit and push to GitHub (or open a pull request to `master`).
5. Review the GitHub Actions run before proceeding.

### Inspecting Pipeline Results & Diagnosing Failures

1. Open **https://github.com/Preshyx/bizops-platform/actions** and click the latest workflow run.
2. Review the **Summary** page for the `pip-audit` table and `Trivy` severity breakdown, and download JSON artifacts if needed.
3. Click any failed job (`test`, `dependency-scan`, `docker`, or `publish`) to expand the failing step logs:
   - **Migration/DB failure (`test`):** Check the `postgres` service startup step and `alembic upgrade head` output.
   - **Test failure (`test`):** Review the `pytest -v` assertion output and verify the CI test user insert succeeded.
   - **Docker build failure (`docker`):** Inspect the Buildx step log and confirm `.dockerignore` excludes `.venv`/`.env` without excluding `alembic.ini` or `backend/`.
   - **GHCR permission failure (`publish`):** Confirm **Settings → Actions → General → Workflow permissions** allows packages write access for the repository.

## Infrastructure as Code Preparation (Step 7 — Planning Only)

No AWS resources are provisioned yet. Planning documents and Terraform scaffolding live under `infrastructure/terraform/`:

- `infrastructure/terraform/README.md` — Terraform concepts guide, local vs. remote state explanation, and AWS security preparation.
- `infrastructure/terraform/AWS_ARCHITECTURE_PLAN.md` — Proposed VPC, public/private subnets, routing, security groups, IAM least-privilege roles, compute/database options, monitoring, and cost considerations.
- `infrastructure/terraform/` — Starter root configuration and `environments/dev/` + `modules/networking/` + `modules/security/` structure ready for review before any `terraform init` / `plan` / `apply`.

> **Safety Note:** `terraform apply` must not be run until you review the architecture, authentication setup, and cost estimates.

## Roadmap & Next Steps

- **Completed:** Docker containerisation, security hardening, and documentation (Step 5); GitHub Actions CI/CD with Buildx, `pip-audit`, Trivy, and GHCR publishing workflow (Step 6).
- **Prepared (Not Deployed):** Terraform project skeleton, concepts guide, and AWS architecture plan (Step 7).
- **Next:** Push and verify the live GitHub Actions workflow run, review Step 7 architecture/cost decisions, and configure AWS IAM Identity Center / OIDC before provisioning any cloud infrastructure.
