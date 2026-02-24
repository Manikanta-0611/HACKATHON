# ─────────────────────────────────────────
# TRAINING PHASE
# Run this file ONCE to train and save model
# ─────────────────────────────────────────

import csv
import numpy as np
from sklearn.linear_model import LinearRegression
import joblib

print("🔄 Loading dataset...")

# Load CSV
rows = []
with open("city_day.csv", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row.get("AQI") and row["AQI"].strip():
            try:
                rows.append({
                    "City": row["City"],
                    "Date": row["Date"],
                    "AQI":  float(row["AQI"])
                })
            except:
                continue

print(f"✅ Loaded {len(rows)} rows")

# ─────────────────────────────────────────
# Prepare training data
# X = day number (0,1,2,3...)
# y = AQI value for that day
# ─────────────────────────────────────────
print("🔄 Preparing training data...")

# Sort all rows by date
rows = sorted(rows, key=lambda r: r["Date"])

# Convert to numbers
X = np.array(range(len(rows))).reshape(-1, 1)
y = np.array([r["AQI"] for r in rows])

print(f"✅ Training data ready: {len(X)} samples")

# ─────────────────────────────────────────
# TRAIN THE MODEL
# ─────────────────────────────────────────
print("🔄 Training model...")

model = LinearRegression()
model.fit(X, y)

print(f"✅ Model trained!")
print(f"✅ Model score (R²): {round(model.score(X, y), 4)}")

# ─────────────────────────────────────────
# SAVE THE MODEL TO DISK
# This creates model.pkl file
# ─────────────────────────────────────────
joblib.dump(model, "model.pkl")
print("✅ Model saved to model.pkl")
print("🎉 Training complete! Now run app.py for inference.")