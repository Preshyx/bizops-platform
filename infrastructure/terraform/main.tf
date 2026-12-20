# BizOps Platform - Root Terraform Configuration (PLANNING SCAFFOLD ONLY)
#
# No AWS resources are declared or deployed yet.
# Modules under ./modules/ are prepared as clean starter skeletons for Step 7.6+.
# Do NOT run `terraform apply` until architecture, authentication, and costs
# have been reviewed and approved.

module "networking" {
  source = "./modules/networking"

  project_name         = var.project_name
  environment          = var.environment
  vpc_cidr             = var.vpc_cidr
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
  availability_zones   = var.availability_zones
}

module "security" {
  source = "./modules/security"

  project_name = var.project_name
  environment  = var.environment
  vpc_id       = module.networking.vpc_id
}
