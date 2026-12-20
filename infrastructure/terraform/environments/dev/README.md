# Dev Environment (`environments/dev/`)

This folder holds environment-specific variable templates for the `dev` environment.

- Copy `terraform.tfvars.example` to `terraform.tfvars` only when ready to run `terraform plan` (note: `*.tfvars` is git-ignored so secrets are never committed).
- No AWS resources are currently defined or deployed.
