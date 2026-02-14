import os
import logging
from datetime import datetime, timedelta

import clickhouse_connect
from airflow import DAG
from airflow.models import DagModel
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.utils.session import create_session
import pandas as pd

logger = logging.getLogger(__name__)


def unpause_dag():
    try:
        with create_session() as session:
            dag = session.query(DagModel).filter(DagModel.dag_id == 'report_etl').first()
            if dag and dag.is_paused:
                dag.is_paused = False
                session.commit()
    except Exception:
        pass


default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2026, 2, 14),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(seconds=30),
    'execution_timeout': timedelta(minutes=2),
}

dag = DAG(
    'report_etl',
    default_args=default_args,
    description='ETL process for report mart',
    schedule_interval='* * * * *',
    catchup=False,
    max_active_runs=1,
)

unpause_dag()


def get_clickhouse_client():
    return clickhouse_connect.get_client(
        host='clickhouse',
        port=8123,
        username='default',
        password='',
        database='default',
        connect_timeout=10
    )

def create_clickhouse_table(**context):
    client = get_clickhouse_client()
    result = client.query("SHOW TABLES")
    tables = [row[0] for row in result.result_rows]
    
    if 'report_mart' not in tables:
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS report_mart (
            user_id String,
            full_name String,
            email String,
            prosthesis_id String,
            prosthesis_model String,
            date Date,
            total_events UInt32,
            avg_signal_strength Float32,
            avg_battery_level UInt8,
            min_battery_level UInt8,
            max_battery_level UInt8,
            grip_events UInt32,
            release_events UInt32,
            rotate_events UInt32,
            flex_events UInt32,
            extend_events UInt32,
            updated_at DateTime DEFAULT now()
        ) ENGINE = MergeTree()
        PARTITION BY toYYYYMM(date)
        ORDER BY (user_id, date)
        """
        client.command(create_table_sql)

def extract_and_transform(**context):
    execution_date = context['execution_date']
    yesterday = execution_date.date() - timedelta(days=1)
    
    telemetry_hook = PostgresHook(postgres_conn_id='postgres_telemetry')
    crm_hook = PostgresHook(postgres_conn_id='postgres_crm')
    
    telemetry_sql = """
    SELECT 
        te.user_id,
        te.prosthesis_id,
        DATE(te.timestamp) as date,
        COUNT(*) as total_events,
        AVG(te.signal_strength) as avg_signal_strength,
        AVG(te.battery_level) as avg_battery_level,
        MIN(te.battery_level) as min_battery_level,
        MAX(te.battery_level) as max_battery_level,
        COUNT(CASE WHEN te.event_type = 'grip' THEN 1 END) as grip_events,
        COUNT(CASE WHEN te.event_type = 'release' THEN 1 END) as release_events,
        COUNT(CASE WHEN te.event_type = 'rotate' THEN 1 END) as rotate_events,
        COUNT(CASE WHEN te.event_type = 'flex' THEN 1 END) as flex_events,
        COUNT(CASE WHEN te.event_type = 'extend' THEN 1 END) as extend_events
    FROM telemetry_events te
    WHERE DATE(te.timestamp) = %s
    GROUP BY te.user_id, te.prosthesis_id, DATE(te.timestamp)
    """
    
    telemetry_df = telemetry_hook.get_pandas_df(sql=telemetry_sql, parameters=[yesterday])
    
    if telemetry_df.empty:
        return
    
    crm_sql = """
    SELECT 
        c.user_id,
        c.full_name,
        c.email,
        p.prosthesis_id,
        p.model as prosthesis_model
    FROM clients c
    JOIN prostheses p ON c.user_id = p.user_id
    """
    
    crm_df = crm_hook.get_pandas_df(sql=crm_sql)
    merged_df = telemetry_df.merge(crm_df, on=['user_id', 'prosthesis_id'], how='left')
    merged_df.to_csv('/tmp/report_mart_data.csv', index=False)

def load_to_clickhouse(**context):
    input_file = '/tmp/report_mart_data.csv'
    
    if not os.path.exists(input_file):
        return
    
    df = pd.read_csv(input_file)
    if df.empty:
        return
    
    df = df.fillna(0)
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date']).dt.date
    
    client = get_clickhouse_client()
    
    data_to_insert = []
    for _, row in df.iterrows():
        data_to_insert.append((
            str(row['user_id']), str(row['full_name']), str(row['email']),
            str(row['prosthesis_id']), str(row['prosthesis_model']),
            row['date'], int(row['total_events']), float(row['avg_signal_strength']),
            int(row['avg_battery_level']), int(row['min_battery_level']),
            int(row['max_battery_level']), int(row['grip_events']),
            int(row['release_events']), int(row['rotate_events']),
            int(row['flex_events']), int(row['extend_events'])
        ))
    
    if data_to_insert:
        client.insert('report_mart', data_to_insert, column_names=[
            'user_id', 'full_name', 'email', 'prosthesis_id', 'prosthesis_model',
            'date', 'total_events', 'avg_signal_strength', 'avg_battery_level',
            'min_battery_level', 'max_battery_level', 'grip_events', 'release_events',
            'rotate_events', 'flex_events', 'extend_events'
        ])
    
    try:
        os.remove(input_file)
    except:
        pass

create_table = PythonOperator(
    task_id='create_clickhouse_table',
    python_callable=create_clickhouse_table,
    dag=dag,
)

extract = PythonOperator(
    task_id='extract_and_transform',
    python_callable=extract_and_transform,
    dag=dag,
)

load = PythonOperator(
    task_id='load_to_clickhouse',
    python_callable=load_to_clickhouse,
    dag=dag,
)

start = DummyOperator(task_id='start', dag=dag)
end = DummyOperator(task_id='end', dag=dag)


start >> create_table >> extract >> load >> end
