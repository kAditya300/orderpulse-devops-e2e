output "rds_endpoint" {
  description = "Connection address for the new AWS RDS PostgreSQL database"
  value       = aws_db_instance.postgres.endpoint
}

output "eks_cluster_name" {
  description = "Name of the new AWS EKS cluster"
  value       = aws_eks_cluster.main.name
}

output "configure_kubectl_command" {
  description = "Run this command to connect kubectl to AWS EKS"
  value       = "aws eks update-kubeconfig --region ${var.aws_region} --name ${aws_eks_cluster.main.name}"
}
