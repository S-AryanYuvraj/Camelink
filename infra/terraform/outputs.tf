output "ec2_public_ip" {
  description = "Public Elastic IP of the Camelink EC2 host"
  value       = aws_eip.camelink_eip.public_ip
}

output "ec2_instance_id" {
  description = "Instance ID of the provisioned EC2 server"
  value       = aws_instance.camelink_server.id
}

output "s3_bucket_website_endpoint" {
  description = "Website endpoint URL for S3 static hosting"
  value       = aws_s3_bucket_website_configuration.frontend_site.website_endpoint
}
