# Security Module Skeleton (Step 7.7 - NOT YET IMPLEMENTED)
#
# Planned resources to add after architecture & cost approval:
# - aws_security_group.alb: allow inbound 80/443 from Internet (0.0.0.0/0)
# - aws_security_group.backend: allow inbound 8000 ONLY from aws_security_group.alb
# - aws_security_group.database: allow inbound 5432 ONLY from aws_security_group.backend
# - Least-privilege IAM execution & task roles (no wildcard AdministratorAccess)
