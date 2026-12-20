# Outputs will be populated once modules declare real AWS resources
# after Step 7 architecture and cost review approval.

output "planned_environment" {
  description = "Target environment configured for this Terraform root module."
  value       = var.environment
}

output "planned_region" {
  description = "Target AWS region configured for this Terraform root module."
  value       = var.aws_region
}

output "planned_vpc_cidr" {
  description = "CIDR block planned for the BizOps VPC (not yet provisioned)."
  value       = var.vpc_cidr
}
