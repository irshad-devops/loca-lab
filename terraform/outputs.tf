output "flight_data_bucket" {
  description = "MinIO bucket used by the DataOps pipeline"
  value       = minio_s3_bucket.flight_data.bucket
}

output "minio_endpoint" {
  description = "Local MinIO API endpoint"
  value       = var.minio_server
}
