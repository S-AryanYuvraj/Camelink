variable "aws_region" {
  description = "AWS deployment region"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment identifier (e.g., dev, prod)"
  type        = string
  default     = "production"
}

variable "instance_type" {
  description = "EC2 instance size for running Camelink backend and database"
  type        = string
  default     = "t3.small"
}

variable "key_name" {
  description = "Name of existing AWS EC2 Key Pair for SSH access"
  type        = string
  default     = "camelink-key"
}

variable "s3_bucket_name" {
  description = "Globally unique S3 bucket name for Camelink static frontend assets"
  type        = string
  default     = "camelink-static-assets-app"
}
