FROM apache/airflow:2.7.0

USER root
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow
WORKDIR /opt/airflow

COPY --chown=airflow:airflow requirements.txt .

ENV PYTHONPATH="${PYTHONPATH}:/home/airflow/.local/lib/python3.8/site-packages"

RUN pip install --no-cache-dir --user -r requirements.txt

RUN mkdir -p /opt/airflow/dags /opt/airflow/logs /opt/airflow/plugins /opt/airflow/config /opt/airflow/data

COPY --chown=airflow:airflow dags/ /opt/airflow/dags/
