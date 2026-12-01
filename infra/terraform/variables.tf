variable "aws_region" {
  description = "AWS region for the EKS cluster."
  type        = string
  default     = "us-west-2"
}

variable "environment" {
  description = "Environment name used in resource tags."
  type        = string
  default     = "production"
}

variable "cluster_name" {
  description = "Name of the EKS cluster."
  type        = string
  default     = "aquapulse"
}

variable "kubernetes_version" {
  description = "Supported Kubernetes control-plane version."
  type        = string
  default     = "1.36"
}

variable "cluster_endpoint_public_access_cidrs" {
  description = "CIDR ranges allowed to reach the EKS public API endpoint."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "node_instance_type" {
  description = "EC2 instance type used by the managed node group."
  type        = string
  default     = "t3.medium"
}
