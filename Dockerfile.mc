FROM local-dataops-airflow:2.7.1

COPY --chmod=755 mc.linux-amd64.RELEASE.2025-08-13T08-35-41Z /usr/local/bin/mc

ENTRYPOINT ["mc"]
