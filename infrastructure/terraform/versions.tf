terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Local state is used during initial learning (Step 7.5).
  # Remote state (S3 + DynamoDB locking or S3 native lockfile) can be
  # configured later ONLY after approving AWS account & cost setup.
}
