terraform {
  required_version = ">= 1.5.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# 1. Virtual Private Cloud (VPC)
resource "aws_vpc" "camelink_vpc" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name        = "camelink-vpc-${var.environment}"
    Environment = var.environment
  }
}

# 2. Public Subnet
resource "aws_subnet" "camelink_public_subnet" {
  vpc_id                  = aws_vpc.camelink_vpc.id
  cidr_block              = "10.0.1.0/24"
  map_public_ip_on_launch = true
  availability_zone       = "${var.aws_region}a"

  tags = {
    Name        = "camelink-public-subnet-${var.environment}"
    Environment = var.environment
  }
}

# 3. Internet Gateway
resource "aws_internet_gateway" "camelink_igw" {
  vpc_id = aws_vpc.camelink_vpc.id

  tags = {
    Name        = "camelink-igw-${var.environment}"
    Environment = var.environment
  }
}

# 4. Route Table
resource "aws_route_table" "camelink_public_rt" {
  vpc_id = aws_vpc.camelink_vpc.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.camelink_igw.id
  }

  tags = {
    Name        = "camelink-public-rt-${var.environment}"
    Environment = var.environment
  }
}

resource "aws_route_table_association" "camelink_public_rta" {
  subnet_id      = aws_subnet.camelink_public_subnet.id
  route_table_id = aws_route_table.camelink_public_rt.id
}

# 5. Security Group
resource "aws_security_group" "camelink_sg" {
  name        = "camelink-sg-${var.environment}"
  description = "Allow HTTP, HTTPS, and SSH inbound traffic"
  vpc_id      = aws_vpc.camelink_vpc.id

  ingress {
    description = "SSH from anywhere (restrict in high-sec environments)"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "HTTP traffic"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "HTTPS traffic"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "Allow all outbound traffic"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name        = "camelink-sg-${var.environment}"
    Environment = var.environment
  }
}

# 6. Ubuntu 24.04 LTS AMI Data Source
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# 7. EC2 Instance
resource "aws_instance" "camelink_server" {
  ami                    = data.aws_ami.ubuntu.id
  instance_type          = var.instance_type
  key_name               = var.key_name
  subnet_id              = aws_subnet.camelink_public_subnet.id
  vpc_security_group_ids = [aws_security_group.camelink_sg.id]

  root_block_device {
    volume_size           = 30
    volume_type           = "gp3"
    delete_on_termination = true
  }

  tags = {
    Name        = "camelink-server-${var.environment}"
    Environment = var.environment
  }
}

# 8. Elastic IP for static EC2 address
resource "aws_eip" "camelink_eip" {
  instance = aws_instance.camelink_server.id
  domain   = "vpc"

  tags = {
    Name        = "camelink-eip-${var.environment}"
    Environment = var.environment
  }
}

# 9. S3 Bucket for Static Assets / Frontend Hosting
resource "aws_s3_bucket" "frontend_bucket" {
  bucket = var.s3_bucket_name

  tags = {
    Name        = "camelink-frontend-${var.environment}"
    Environment = var.environment
  }
}

resource "aws_s3_bucket_website_configuration" "frontend_site" {
  bucket = aws_s3_bucket.frontend_bucket.id

  index_document {
    suffix = "index.html"
  }

  error_document {
    key = "index.html"
  }
}
