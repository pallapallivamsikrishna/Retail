import os
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

FEATURES = [
    "store", "dept", "temperature", "fuel_price", "markdown1", "markdown2",
    "markdown3", "markdown4", "markdown5", "cpi", "unemployment", "year",
    "month", "week", "quarter", "isholiday", "lag_1", "rolling_4w",
]

BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = Path(os.getenv("WALMART_DATASET_PATH", "C:/Users/RamaKrishna/Downloads/walmart_finalone_dataset.csv"))
MODEL_PATH = BASE_DIR / "ml" / "demand_model.joblib"


def train() -> dict:
    frame = pd.read_csv(DATASET_PATH, parse_dates=["date"])
    frame["isholiday"] = frame["isholiday"].astype(int)
    frame = frame.dropna(subset=FEATURES + ["weekly_sales"])
    frame = frame.sort_values("date")

    split = int(len(frame) * 0.8)
    train_frame = frame.iloc[:split]
    test_frame = frame.iloc[split:]
    model = HistGradientBoostingRegressor(
        max_iter=250,
        learning_rate=0.08,
        max_leaf_nodes=31,
        random_state=42,
    )
    model.fit(train_frame[FEATURES], train_frame["weekly_sales"])
    predictions = model.predict(test_frame[FEATURES])
    mae = mean_absolute_error(test_frame["weekly_sales"], predictions)
    joblib.dump({"model": model, "features": FEATURES}, MODEL_PATH)
    return {
        "model_path": str(MODEL_PATH),
        "training_rows": len(train_frame),
        "test_rows": len(test_frame),
        "mean_absolute_error": round(float(mae), 2),
        "target": "weekly_sales",
    }


if __name__ == "__main__":
    print(train())
