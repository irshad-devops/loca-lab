# ==================================================
# LOCAL DATAOPS INFRASTRUCTURE
# Terraform manages MinIO object storage
# ==================================================

resource "minio_s3_bucket" "flight_data" {
  bucket = "flight-data"
  acl    = "private"

  force_destroy = false
}
