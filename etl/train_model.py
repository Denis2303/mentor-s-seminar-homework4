import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from db import wait_db
from s3 import get_client, create_bucket, upload_csv, upload_parquet


def get_score(y, pred):
    mae = mean_absolute_error(y, pred)
    rmse = np.sqrt(mean_squared_error(y, pred))
    r2 = r2_score(y, pred)
    return mae, rmse, r2


def main():
    engine = wait_db()
    client = get_client()
    create_bucket(client)
    df = pd.read_sql("select * from mart_ml_dataset order by date, well_id", engine)

    cols = [
        "well_id",
        "avg_pump_speed_rpm",
        "avg_pump_current",
        "avg_pressure_in",
        "avg_pressure_out",
        "avg_temperature",
        "avg_vibration",
        "avg_oil_flow_rate",
        "pump_work_hours",
        "power_proxy",
    ]

    df = df.dropna(subset=cols + ["daily_oil_ton"]).copy()
    x = df[cols]
    y = df["daily_oil_ton"]

    border = int(len(df) * 0.8)
    x_train = x.iloc[:border]
    x_test = x.iloc[border:]
    y_train = y.iloc[:border]
    y_test = y.iloc[border:]
    test_info = df.iloc[border:][["date", "well_id"]].copy()

    models = {
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(n_estimators=80, random_state=42),
    }

    metrics = []
    predictions = []
    os.makedirs("outputs", exist_ok=True)

    for name, model in models.items():
        model.fit(x_train, y_train)
        pred = model.predict(x_test)
        mae, rmse, r2 = get_score(y_test, pred)
        metrics.append({
            "task": "daily_oil_rate_prediction",
            "model_name": name,
            "mae": mae,
            "rmse": rmse,
            "r2": r2,
            "rows_train": len(x_train),
            "rows_test": len(x_test),
        })
        part = test_info.copy()
        part["model_name"] = name
        part["actual_value"] = y_test.values
        part["predicted_value"] = pred
        part["abs_error"] = abs(part["actual_value"] - part["predicted_value"])
        predictions.append(part)
        with open(f"outputs/{name}.pkl", "wb") as f:
            pickle.dump(model, f)

    metrics_df = pd.DataFrame(metrics)
    predictions_df = pd.concat(predictions, ignore_index=True)

    metrics_df.to_sql("ml_metrics", engine, if_exists="replace", index=False)
    predictions_df.to_sql("ml_predictions", engine, if_exists="replace", index=False)
    metrics_df.to_csv("outputs/ml_metrics.csv", index=False)
    predictions_df.to_csv("outputs/ml_predictions.csv", index=False)

    upload_csv(client, metrics_df, "ml/ml_metrics.csv")
    upload_csv(client, predictions_df, "ml/ml_predictions.csv")
    upload_parquet(client, metrics_df, "ml/ml_metrics.parquet")
    upload_parquet(client, predictions_df, "ml/ml_predictions.parquet")

    print(metrics_df)


if __name__ == "__main__":
    main()
