### architecture-bionicpro

### C4 Diagrams

- [Task1](diagrams/Task1)

- [Task2](diagrams/Task2)
![Task2](diagrams/Task2/BionicPRO_C4_model_Task2.png)

### Как проверить, что всё работает:

1. Запускаем всё через `docker compose up -d`
2. Ждём 2 мин пока CRM и Telemetry (postgresql) заполнятся тестовыми данными и агрегированные данные запишутся в OLAP (ClickHouse) через AirFlow DAG.  
![airflow_dag](img/airflow_dag.jpg)  
3. Заходим на UI http://localhost:3000/  
![frontend](img/frontend.jpg)  
4. Логинимся под уже добавленым пользователем Realm  
![realm](img/realm.jpg)  
5. Запрашиваем свой отчёт  
![get_report](img/get_report.jpg)  
6. Получаем отчёт  
![report](img/report.jpg)  

