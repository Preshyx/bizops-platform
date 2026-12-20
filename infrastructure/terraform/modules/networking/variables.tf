variable "project_name" {
  description = "Project prefix for network resource naming."
  type        = string
}

variable "environment" {
  description = "Environment name (e.g., dev)."
  type        = string
}

variable "vpc_cidr" {
  description = "CIDR block for the planned VPC."
  type        = string
}

variable "public_subnet_cidrs" {
  description = "Public subnet CIDR blocks (load balancer / ingress)."
  type        = list(string)
}

variable "private_subnet_cidrs" {
  description = "Private subnet CIDR blocks (app compute / PostgreSQL)."
  type        = list(string)
}

variable "availability_zones" {
  description = "Availability Zones matching the subnet CIDR lists."
  type        = list(string)
}
