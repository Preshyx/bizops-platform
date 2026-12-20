# BizOps Platform — AWS Architecture & Cost Plan (Steps 7.6 – 7.10)

> **PLANNING DOCUMENT ONLY:** No AWS resources have been provisioned. Review architecture choices and cost estimates before running `terraform apply`.

## Proposed Architecture Diagram

```mermaid
flowchart TB
    Internet["Internet Users / Clients"] --> IGW["Internet Gateway (IGW)"]
    IGW --> ALB["Application Load Balancer (Public Subnets)\nHTTPS 443 -> HTTP 8000"]

    subgraph VPC["BizOps VPC (10.0.0.0/16)"]
        subgraph Pub["Public Subnets (10.0.1.0/24, 10.0.2.0/24)"]
            ALB
        end

        subgraph Priv["Private Subnets (10.0.11.0/24, 10.0.12.0/24)"]
            API["BizOps Backend Container\n(FastAPI :8000, non-root)"]
            DB[("PostgreSQL 17\n(RDS / Private Only :5432)")]
        end
    end

    ALB -->|"SG: allow 8000 from ALB SG only"| API
    API -->|"SG: allow 5432 from Backend SG only"| DB
    API -.-> CW["CloudWatch Logs & Alarms"]
```

## 7.6 — Networking Design

| Component | Planned Design | Why |
| --- | --- | --- |
| **VPC** | `10.0.0.0/16` in `us-east-1` (configurable via `var.aws_region`) | Isolated virtual network for BizOps |
| **Public Subnets** | `10.0.1.0/24` (`us-east-1a`), `10.0.2.0/24` (`us-east-1b`) | Hosts the internet-facing load balancer across 2 Availability Zones (required by ALB & RDS subnet groups) |
| **Private Subnets** | `10.0.11.0/24` (`us-east-1a`), `10.0.12.0/24` (`us-east-1b`) | Isolates backend compute and PostgreSQL from direct public internet access |
| **Internet Gateway** | 1 `aws_internet_gateway` attached to VPC | Allows inbound/outbound traffic for public subnets |
| **Route Tables** | Public RT: `0.0.0.0/0` → IGW; Private RT: local VPC route only by default | Keeps database & backend strictly private; avoids unnecessary NAT Gateway costs during learning |

> **Cost tip on NAT Gateway:** A managed AWS NAT Gateway costs ~\$32+/month before traffic fees. For a portfolio/learning environment, consider **either** VPC Interface Endpoints (only for needed services), running a single-AZ dev setup in a locked-down public subnet only for temporary demos, or destroying the stack after testing.

## 7.7 — Security Groups & IAM Roles (Least Privilege)

### Security Groups (Stateful Firewalls)

| Security Group | Inbound Allowed | Outbound Allowed |
| --- | --- | --- |
| `bizops-dev-alb-sg` | TCP `80`/`443` from `0.0.0.0/0` | TCP `8000` to `bizops-dev-backend-sg` |
| `bizops-dev-backend-sg` | TCP `8000` **only** from `bizops-dev-alb-sg` | TCP `5432` to `bizops-dev-db-sg` (+ HTTPS `443` for AWS APIs / image pulls if egress configured) |
| `bizops-dev-db-sg` | TCP `5432` **only** from `bizops-dev-backend-sg` | None required |

Never expose port `5432` to `0.0.0.0/0`.

### IAM Roles

- **Task / Instance Execution Role (`bizops-dev-execution-role`):** Minimal permissions to pull the container image (from ECR/GHCR), write logs to `/ecs/bizops-dev`, and read specific secrets from Secrets Manager / SSM Parameter Store.
- **Application Task Role (`bizops-dev-task-role`):** Starts with zero permissions (add only specific AWS API permissions if the app later uses S3/SES/etc.).
- **GitHub Actions Deploy Role (Step 8):** OIDC-trusted role scoped only to `repo:Preshyx/bizops-platform:ref:refs/heads/master`.

## 7.8 — Application Deployment Options

| Option | Pros | Cons / Cost Considerations | Recommendation |
| --- | --- | --- | --- |
| **ECS Fargate + ALB** | Serverless containers (no EC2 patching), pairs directly with existing `bizops-backend` Docker image, strong portfolio value | ALB (~\$16–18/mo) + Fargate task (~\$9–15/mo for 0.25–0.5 vCPU) + NAT if private | **Best portfolio architecture** for production-style DevOps interviews |
| **EC2 (`t3.micro` / `t4g.micro`) + Docker Compose** | Cheapest for short demos; Free Tier eligible for 12 months on new accounts | Manual OS patching & TLS setup; single point of failure | Good **low-cost learning alternative** if budget is near \$0 |
| **AWS App Runner** | Very simple managed container hosting with built-in HTTPS | Less networking/Terraform depth to showcase (VPC/ALB/SG skills) | Simplest managed option, less educational for SRE/Platform roles |

## 7.9 — Database Architecture Options

| Option | Pros | Cost Considerations | Recommendation |
| --- | --- | --- | --- |
| **Amazon RDS for PostgreSQL (`db.t4g.micro` / `db.t3.micro`, Single-AZ)** | Managed backups, patching, encryption at rest, matches PostgreSQL 17 used locally & in CI | Free Tier eligible (750 hrs/mo, 20 GB gp2/gp3 for 12 months on eligible new accounts); otherwise ~\$13–18/mo | **Recommended** when ready to deploy |
| **Containerised PostgreSQL on EC2 EBS** | Very low cost inside a single demo VM | You manage backups, upgrades, and disk failure recovery | Acceptable only for temporary throwaway demos |

**Secrets management:** Store `POSTGRES_PASSWORD` and `JWT_SECRET_KEY` in **AWS Secrets Manager** (~\$0.40/secret/month) or **SSM Parameter Store Standard SecureString** (**\$0/month**!)—never in Terraform `.tfvars` committed to Git or plaintext task definitions.

## 7.10 — Monitoring & Observability Considerations

- **Logs:** Ship container stdout/stderr (already structured in `backend/app/core/logging_config.py`) to **Amazon CloudWatch Logs** with a short retention policy (e.g., 7–14 days in `dev` to stay free/cheap).
- **Health Checks:** Point the ALB target group health check to `/health` and/or `/health/database` (already implemented!).
- **Alarms (Free Tier covers up to 10 basic alarms):**
  - Target HTTP 5xx error rate spike
  - Unhealthy host count > 0
  - RDS CPU utilization > 80% / FreeStorageSpace low
- **Cost Control:** Set an **AWS Budget** email alert before creating resources and run `terraform destroy` promptly after temporary demo sessions.

## Estimated Monthly AWS Cost Summary (Dev — *Approximations*, Verify Before Applying)

| Component | Free Tier / Minimal Demo | Always-On Dev (ECS Fargate + RDS + ALB) |
| --- | --- | --- |
| VPC, Subnets, IGW, Security Groups, Route Tables | \$0 | \$0 |
| SSM Parameter Store (Standard) | \$0 | \$0 |
| Compute | \$0 (Free Tier `t2/t3.micro` EC2) | ~\$9–15/mo (Fargate 0.25–0.5 vCPU) |
| Load Balancer (ALB) | \$0 (omitted for single VM) | ~\$16–20/mo |
| Database (RDS `db.t4g.micro`, Single-AZ, 20 GB) | \$0 (if Free Tier eligible) | ~\$13–18/mo |
| NAT Gateway (if added to private subnets) | \$0 (avoided) | ~\$32+/mo |
| **Estimated Total** | **\$0 / mo** *(Free Tier eligible)* | **~\$38–53 / mo** *(without NAT)* or **~\$70–85 / mo** *(with NAT)* |

> **Important:** Always verify current AWS regional pricing in the official AWS Pricing Calculator before running `terraform apply`. Prices vary by region, usage, and Free Tier eligibility.
