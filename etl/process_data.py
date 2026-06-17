import pandas as pd
from sqlalchemy import text
from db import wait_db
from s3 import get_client, create_bucket, upload_parquet, upload_csv


def write_table(engine, name, df):
    df.to_sql(name, engine, if_exists="replace", index=False)


def main():
    engine = wait_db()
    client = get_client()
    create_bucket(client)

    wells = pd.read_sql("select * from wells", engine)
    production = pd.read_sql("select * from production", engine)
    deliveries = pd.read_sql("select * from deliveries", engine)
    drivers = pd.read_sql("select * from drivers", engine)
    vehicles = pd.read_sql("select * from vehicles", engine)

    production["date"] = pd.to_datetime(production["date"])
    production["temperature"] = production["temperature"].fillna(production["temperature"].median())
    production["pressure"] = production["pressure"].fillna(production["pressure"].median())
    production["downtime_hours"] = production["downtime_hours"].fillna(0)
    production["oil_ton"] = production["oil_ton"].clip(lower=0)

    prod = production.merge(wells, on="well_id", how="left")
    mart_production_daily = prod.groupby("date", as_index=False).agg(
        total_oil_ton=("oil_ton", "sum"),
        total_gas_m3=("gas_m3", "sum"),
        total_water_m3=("water_m3", "sum"),
        total_energy_kwh=("energy_kwh", "sum"),
        avg_temperature=("temperature", "mean"),
        avg_pressure=("pressure", "mean"),
        downtime_hours=("downtime_hours", "sum"),
    )

    mart_well_kpi = prod.groupby(["well_id", "name", "field_name", "region", "status"], as_index=False).agg(
        avg_daily_oil_ton=("oil_ton", "mean"),
        total_oil_ton=("oil_ton", "sum"),
        avg_pressure=("pressure", "mean"),
        avg_temperature=("temperature", "mean"),
        downtime_hours=("downtime_hours", "sum"),
        days=("date", "nunique"),
    )
    mart_well_kpi["downtime_pct"] = mart_well_kpi["downtime_hours"] / (mart_well_kpi["days"] * 24) * 100

    deliveries["date"] = pd.to_datetime(deliveries["date"])
    mart_logistics = deliveries.merge(drivers, on="driver_id", how="left").merge(vehicles, on="vehicle_id", how="left")
    mart_logistics["cost_per_km"] = mart_logistics["cost_usd"] / mart_logistics["distance_km"]

    with engine.begin() as conn:
        conn.execute(text("drop table if exists mart_ml_dataset cascade"))

    sql = """
    with telemetry_daily as (
        select
            well_id,
            timestamp::date as date,
            avg(pump_speed_rpm) as avg_pump_speed_rpm,
            avg(pump_current) as avg_pump_current,
            avg(pressure_in) as avg_pressure_in,
            avg(pressure_out) as avg_pressure_out,
            avg(temperature) as avg_temperature,
            avg(vibration) as avg_vibration,
            avg(oil_flow_rate) as avg_oil_flow_rate,
            count(*) as pump_work_hours,
            avg(pump_current * pump_speed_rpm) as power_proxy
        from well_telemetry
        group by well_id, timestamp::date
    )
    select
        wt.well_id,
        wt.date,
        td.avg_pump_speed_rpm,
        td.avg_pump_current,
        td.avg_pressure_in,
        td.avg_pressure_out,
        td.avg_temperature,
        td.avg_vibration,
        td.avg_oil_flow_rate,
        td.pump_work_hours,
        td.power_proxy,
        wt.daily_oil_ton
    from well_targets wt
    join lateral (
        select *
        from telemetry_daily td
        where td.well_id = wt.well_id and td.date <= wt.date
        order by td.date desc
        limit 1
    ) td on true
    order by wt.date, wt.well_id
    """
    mart_ml_dataset = pd.read_sql(sql, engine)

    write_table(engine, "mart_production_daily", mart_production_daily)
    write_table(engine, "mart_well_kpi", mart_well_kpi)
    write_table(engine, "mart_logistics", mart_logistics)
    write_table(engine, "mart_ml_dataset", mart_ml_dataset)

    upload_parquet(client, mart_production_daily, "processed/mart_production_daily/data.parquet")
    upload_parquet(client, mart_well_kpi, "processed/mart_well_kpi/data.parquet")
    upload_parquet(client, mart_logistics, "processed/mart_logistics/data.parquet")
    upload_parquet(client, mart_ml_dataset, "processed/mart_ml_dataset/data.parquet")
    upload_csv(client, mart_ml_dataset, "processed/mart_ml_dataset/data.csv")

    print("mart_production_daily", len(mart_production_daily))
    print("mart_well_kpi", len(mart_well_kpi))
    print("mart_logistics", len(mart_logistics))
    print("mart_ml_dataset", len(mart_ml_dataset))


if __name__ == "__main__":
    main()
