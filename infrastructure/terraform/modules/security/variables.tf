variable "project_name" {
  description = "Project prefix for security resource naming."
  type        = string
}

variable "environment" {
  description = "Environment name (e.g., dev)."
  type        = string
}

variable "vpc_id" {
  description = "VPC ID where security groups will be attached."
  type        = string
  default     = null
}
