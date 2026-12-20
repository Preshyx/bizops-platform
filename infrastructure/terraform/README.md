# Terraform Learning & Preparation Guide (Step 7.1 – 7.5)

> **Status:** Planning & scaffolding only. **No AWS resources have been created or deployed.**

## 7.1 — Core Terraform Concepts

| Concept | Plain-English Meaning | BizOps Example |
| --- | --- | --- |
| **Infrastructure as Code (IaC)** | Defining cloud infrastructure (VPCs, databases, permissions) in version-controlled text files instead of clicking in the AWS Console. | All BizOps networking and security live under `infrastructure/terraform/`. |
| **Declarative Configuration** | You describe the *desired end state* ("a VPC with 2 public and 2 private subnets"), and Terraform figures out what to create, update, or delete. | Declaring `vpc_cidr = "10.0.0.0/16"` instead of running manual `aws ec2 create-vpc` commands. |
| **Providers** | Plugins that let Terraform talk to a cloud or service API. | `hashicorp/aws` (`~> 5.0`) in `versions.tf` and `providers.tf`. |
| **Resources** | Individual cloud objects Terraform manages (`aws_vpc`, `aws_subnet`, `aws_security_group`, etc.). | Placeholder plans inside `modules/networking/main.tf` and `modules/security/main.tf`. |
| **Variables** | Parameterized inputs that make Terraform reusable across environments (`dev`, `staging`, `prod`). | `aws_region`, `environment`, and `vpc_cidr` in `variables.tf`. |
| **Outputs** | Values exported after Terraform runs (or passed between modules). | `vpc_id`, `public_subnet_ids`, and `database_security_group_id`. |
| **State (`terraform.tfstate`)** | A JSON file recording what Terraform actually created in AWS so it knows what changed on future runs. | Ignored in `.gitignore` because state can contain sensitive attributes. |
| **Plan & Apply** | `terraform plan` previews changes (read-only dry run); `terraform apply` executes those changes in AWS. | Always inspect `terraform plan` before approving `apply`. |

### Typical Terraform Workflow

```powershell
terraform init       # Download providers & initialize backend (safe, read-only toward AWS)
terraform fmt -check # Verify formatting matches HCL standards
terraform validate   # Check syntax and variable/module wiring
terraform plan       # Preview infrastructure changes (no resources modified)
terraform apply      # Provision changes ONLY after reviewing plan & costs
terraform destroy    # Tear down managed resources when finished
```

## 7.2 — Terraform Installation

Terraform is installed via the official HashiCorp `winget` package (`Hashicorp.Terraform`). Verify with:

```powershell
terraform --version
```

## 7.3 — Directory Structure

```text
infrastructure/terraform/
├── README.md                  # This guide (concepts, AWS auth, state)
├── AWS_ARCHITECTURE_PLAN.md   # Architecture, security, monitoring & cost plan
├── versions.tf                # Terraform & provider version constraints
├── providers.tf               # AWS provider & default tags
├── variables.tf               # Input variable definitions
├── outputs.tf                 # Root outputs
├── main.tf                    # Module wiring (planning scaffold only)
├── environments/
│   └── dev/
│       ├── README.md
│       └── terraform.tfvars.example  # Safe placeholder values
└── modules/
    ├── networking/            # Planned VPC, subnets, IGW, route tables
    └── security/              # Planned security groups & IAM roles
```

This layout mirrors real production Terraform repos while staying small and understandable for a beginner.

## 7.4 — AWS Security Preparation

### Current Local Status

- **AWS CLI (`aws`):** Not installed locally (install later with `winget install --id Amazon.AWSCLI --exact` when ready to begin AWS deployment).
- **AWS Credentials:** None configured or printed. No IAM access keys were created.

### Recommended Authentication Practices (Least Privilege)

1. **Never use the AWS root account** for daily work or Terraform. Enable MFA on the root account and lock it away.
2. **Avoid long-lived static IAM access keys** (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`) whenever possible.
3. **For local human development:** Use **AWS IAM Identity Center (SSO)** with short-lived temporary credentials (`aws sso login`).
4. **For GitHub Actions CI/CD (future Step 8):** Configure **GitHub OIDC Federation** (`aws-actions/configure-aws-credentials`) so GitHub exchanges a short-lived token for an IAM role—zero stored static AWS keys in GitHub Secrets!
5. **Least-privilege IAM:** Grant only the specific permissions needed for BizOps (`vpc`, `ecs`/`ec2`, `rds`, `iam` scoped to `bizops-*`, `logs`) rather than `AdministratorAccess`.
6. **Budget Guardrails First:** Before provisioning *any* AWS resource, configure an **AWS Budget** alert (e.g., \$5 and \$10/month thresholds with email notifications).

## 7.5 — Terraform State Preparation (Local vs. Remote)

| Aspect | Local State (`terraform.tfstate` on disk) | Remote State (S3 + State Locking) |
| --- | --- | --- |
| **Where it lives** | Your computer (`infrastructure/terraform/terraform.tfstate`) | Encrypted Amazon S3 bucket (+ locking via S3 lockfile / DynamoDB) |
| **Cost** | **\$0** (free) | Small S3 cost (usually pennies/month, or Free Tier eligible) |
| **Team / CI/CD support** | Poor (cannot safely share across machines or GitHub Actions) | Excellent (shared source of truth with locking to prevent corruption) |
| **Backup & security risk** | If disk fails, state is lost; must stay `.gitignore`d | Versioning + SSE encryption + IAM access control |
| **When to use for BizOps** | **Now (Step 7 learning & planning)** | Later, **only after** approving AWS account & budget setup |

> **Rule:** Never commit `*.tfstate`, `*.tfstate.*`, or `*.tfvars` files to Git. They are already excluded in the root `.gitignore`.
