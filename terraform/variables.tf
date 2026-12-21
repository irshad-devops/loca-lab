variable "minio_server" {
  description = "Local MinIO API endpoint"
  type        = string
  default     = "localhost:9000"
}

variable "minio_user" {
  description = "MinIO access username"
  type        = string
  sensitive   = true
}

variable "minio_password" {
  description = "MinIO access password"
  type        = string
  sensitive   = true
}
