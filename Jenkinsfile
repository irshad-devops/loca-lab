pipeline {
    agent {
        node {
            label 'built-in'
            customWorkspace '/home/marwat/jenkins-workspace/loca-lab'
        }
    }

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        PROJECT_NAME = 'loca-lab'

        // PostgreSQL configuration
        POSTGRES_USER = 'airflow'
        POSTGRES_DB = 'flight_analytics'

        // Superset configuration
        SUPERSET_DB_NAME = 'superset_db'
        SUPERSET_ADMIN_USERNAME = 'admin'

        // Airflow credentials
        AIRFLOW_ADMIN_PASSWORD = credentials('airflow-admin-password')
        AIRFLOW_CONN_POSTGRES_DEFAULT = credentials('airflow-postgres-connection')
        AIRFLOW_DB_CONN = credentials('airflow-db-connection')
        AIRFLOW_FERNET_KEY = credentials('airflow-fernet-key')
        AIRFLOW_RESULT_BACKEND = credentials('airflow-result-backend')

        // MinIO credentials
        MINIO_ROOT_USER = credentials('minio-root-user')
        MINIO_ROOT_PASSWORD = credentials('minio-root-password')

        // PostgreSQL credentials
        POSTGRES_PASSWORD = credentials('postgres-password')

        // Superset credentials
        SUPERSET_ADMIN_PASSWORD = credentials('superset-admin-password')
        SUPERSET_DB_CONN = credentials('superset-db-connection')
        SUPERSET_SECRET_KEY = credentials('superset-secret-key')

        // Vault credentials
        VAULT_TOKEN = credentials('vault-token')
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Validate Compose') {
            steps {
                sh '''
                    docker compose config --quiet
                    echo "Docker Compose validation passed."
                '''
            }
        }

        stage('Python Syntax Check') {
            steps {
                sh '''
                    python3 -m py_compile dags/*.py scripts/*.py
                    echo "Python syntax validation passed."
                '''
            }
        }

        stage('Build Images') {
            steps {
                sh '''
                    docker compose build \
                        airflow-webserver \
                        airflow-scheduler \
                        airflow-worker \
                        superset
                '''
            }
        }

        stage('Update MinIO') {
            when {
                branch 'main'
            }
            steps {
                sh '''
                    docker compose up -d --force-recreate minio
                '''

                // Wait for MinIO and verify authentication.
                sh '''
                    docker compose run --rm --no-deps \
                        --entrypoint /bin/sh minio-init -c '
                            set -eu

                            attempt=0

                            until mc alias set local http://minio:9000 \
                                "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" \
                                >/dev/null 2>&1
                            do
                                attempt=$((attempt + 1))

                                if [ "$attempt" -ge 30 ]; then
                                    echo "MinIO connection failed."
                                    exit 1
                                fi

                                sleep 2
                            done

                            mc admin info local >/dev/null

                            echo "MinIO authentication verified."
                        '
                '''
            }
        }

        stage('Terraform Init and Validate') {
            when {
                branch 'main'
            }
            steps {
                dir('terraform') {
                    sh '''
                        terraform init -input=false
                        terraform validate

                        echo "Terraform validation passed."
                    '''
                }
            }
        }

        stage('Terraform Plan') {
            when {
                branch 'main'
            }
            steps {
                withCredentials([
                    string(
                        credentialsId: 'minio-root-user',
                        variable: 'TF_VAR_minio_user'
                    ),
                    string(
                        credentialsId: 'minio-root-password',
                        variable: 'TF_VAR_minio_password'
                    )
                ]) {
                    dir('terraform') {
                        sh '''
                            terraform plan \
                                -input=false \
                                -out=tfplan
                        '''
                    }
                }
            }
        }

        stage('Data Quality Validation') {
            steps {
                sh '''
                    docker compose run --rm --no-deps airflow-webserver \
                        python /opt/airflow/scripts/validate_flights.py
                '''
            }
        }

        stage('Deployment Approval') {
            when {
                branch 'main'
            }
            steps {
                input message: 'Approve Terraform infrastructure and DataOps deployment?'
            }
        }

        stage('Terraform Apply') {
            when {
                branch 'main'
            }
            steps {
                withCredentials([
                    string(
                        credentialsId: 'minio-root-user',
                        variable: 'TF_VAR_minio_user'
                    ),
                    string(
                        credentialsId: 'minio-root-password',
                        variable: 'TF_VAR_minio_password'
                    )
                ]) {
                    dir('terraform') {
                        sh '''
                            terraform apply \
                                -input=false \
                                -auto-approve \
                                tfplan

                            terraform output
                        '''
                    }
                }
            }
        }

        stage('Upload Dataset to MinIO') {
            when {
                branch 'main'
            }
            steps {
                sh '''
                    docker compose run --rm minio-init
                '''
            }
        }

        stage('Deploy DataOps Services') {
            when {
                branch 'main'
            }
            steps {
                sh '''
                    docker compose up -d \
                        postgres \
                        redis \
                        vault \
                        spark-master \
                        spark-worker \
                        prometheus \
                        grafana \
                        loki \
                        statsd-exporter \
                        superset \
                        fluent-bit \
                        airflow-init \
                        airflow-webserver \
                        airflow-scheduler \
                        airflow-worker
                '''
            }
        }

        stage('Deployment Verification') {
            when {
                branch 'main'
            }
            steps {
                sh '''
                    echo "===== CONTAINER STATUS ====="
                    docker compose ps

                    echo
                    echo "===== TERRAFORM STATE ====="
                    terraform -chdir=terraform state list

                '''
            }
        }
    }

    post {
        success {
            echo 'Local DataOps pipeline completed successfully.'
        }

        failure {
            echo 'Local DataOps pipeline failed. Check the stage logs.'
        }
    }
}
