# Big Data и ML

Проект делает 4 части задания:

1. инфраструктура через Docker Compose
2. ETL из PostgreSQL в MinIO
3. обработка данных в Jupyter
4. ML модель и метрики

## Запуск

```bash
docker compose up -d --build
```

Jupyter:

```text
http://localhost:8889
```

MinIO:

```text
http://localhost:9011
```

Логин MinIO:

```text
minioadmin / minioadmin
```

## Запуск пайплайна

```bash
docker compose exec jupyter bash -lc "cd /home/jovyan/work && python etl/run_pipeline.py"
```

## Проверка таблиц

```bash
docker compose exec postgres psql -U oil_user -d oil_dw -c "\dt"
```

```bash
docker compose exec postgres psql -U oil_user -d oil_dw -c "select * from ml_metrics;"
```

```bash
docker compose exec postgres psql -U oil_user -d oil_dw -c "select * from ml_predictions limit 10;"
```

## Что создается

В PostgreSQL появляются таблицы:

```text
mart_production_daily
mart_well_kpi
mart_logistics
mart_ml_dataset
ml_metrics
ml_predictions
```

В MinIO появляются папки:

```text
raw/
processed/
ml/
```

## Ноутбуки

```text
notebooks/01_data_processing.ipynb
notebooks/02_ml.ipynb
```

## Остановка

```bash
docker compose down
```

Если надо удалить все данные:

```bash
docker compose down -v
```
