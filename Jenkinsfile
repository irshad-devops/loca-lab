pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    environment {
        PROJECT_NAME = 'loca-lab'
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Validate Compose') {
            steps {
                sh 'docker compose config --quiet'
            }
        }

        stage('Python Syntax Check') {
            steps {
                sh '''
                    python3 -m py_compile dags/*.py scripts/*.py
                '''
            }
        }

        stage('Build Images') {
            steps {
                sh '''
                    docker compose build airflow-webserver airflow-scheduler airflow-worker superset
                '''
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
                input message: 'Approve deployment of the local DataOps pipeline?'
            }
        }

        stage('Deploy') {
            when {
                branch 'main'
            }
            steps {
                sh '''
                    docker compose up -d
                '''
            }
        }

        stage('Deployment Verification') {
            when {
                branch 'main'
            }
            steps {
                sh '''
                    docker compose ps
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
