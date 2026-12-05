FROM apache/airflow:2.10.5-python3.11
COPY requirements.txt /tmp/warehouse-requirements.txt
RUN python -m venv /home/airflow/dbt-venv \
    && /home/airflow/dbt-venv/bin/pip install --no-cache-dir -r /tmp/warehouse-requirements.txt
ENV DBT_BIN_DIR=/home/airflow/dbt-venv/bin
