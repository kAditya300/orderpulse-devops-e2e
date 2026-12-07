variable "aws_region" {
  description = "AWS region to deploy OrderPulse infrastructure"
  type        = string
  default     = "ap-southeast-2"
}

variable "project_name" {
  description = "Prefix used for naming all AWS resources"
  type        = string
  default     = "orderpulse"
}

variable "db_password" {
  description = "Master password for AWS RDS PostgreSQL"
  type        = string
  sensitive   = true
}
