from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime, timedelta
import csv
import joblib

app = Flask(__name__)
CORS(app)

WAQI_TOKEN = "325398a707c0cf700dc9be7bd2b5ccee039790c6"

CSV_PATH = r"C:\Users\dhanu\OneDrive\Desktop\backend\city_day.csv"
df = None

# ─────────────────────────────────────────
# LOAD KAGGLE DATASET ON STARTUP
# ─────────────────────────────────────────
def load_dataset():
    global df
    print(f"🔄 Trying to load: {CSV_PATH}")
    try:
        rows = []
        with open(CSV_PATH, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("AQI") and row["AQI"].strip():
                    try:
                        row["AQI"] = float(row["AQI"])
                        rows.append(row)
                    except:
                        continue
        df = rows
        print(f"✅ Dataset loaded: {len(df)} rows")
        cities = sorted(list(set(r["City"] for r in df)))
        print(f"✅ Cities found: {cities}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"❌ Dataset load failed: {e}")
        df = None

# ── CALL IT HERE (this was missing!) ──────
load_dataset()

# ─────────────────────────────────────────
# HELPER: WAQI live fetch
# ─────────────────────────────────────────
def fetch_waqi(city):
    url = f"https://api.waqi.info/feed/{city}/?token={WAQI_TOKEN}"
    res = requests.get(url)
    data = res.json()
    if data["status"] != "ok":
        return None
    return data["data"]

# ─────────────────────────────────────────
# HELPER: Severity label
# ─────────────────────────────────────────
def get_severity(aqi):
    if aqi <= 50:   return "Good"
    if aqi <= 100:  return "Moderate"
    if aqi <= 150:  return "Unhealthy for Sensitive Groups"
    if aqi <= 200:  return "Unhealthy"
    if aqi <= 300:  return "Very Unhealthy"
    return "Hazardous"

# ─────────────────────────────────────────
# HELPER: Get real history from CSV for a city
# ─────────────────────────────────────────
def get_city_history(city_name):
    if df is None:
        return None

    city_rows = [r for r in df
                 if r["City"].lower() == city_name.lower()]

    if not city_rows:
        city_rows = [r for r in df
                     if city_name.lower() in r["City"].lower()]

    if not city_rows:
        return None

    city_rows = sorted(city_rows, key=lambda r: r["Date"])[-30:]

    history = []
    for row in city_rows:
        try:
            date = datetime.strptime(row["Date"], "%Y-%m-%d")
            history.append({
                "date": date.strftime("%b %d"),
                "aqi":  int(float(row["AQI"]))
            })
        except:
            continue
    return history if history else None

# ─────────────────────────────────────────
# INFERENCE PHASE
# Load pre-trained model from disk
# ─────────────────────────────────────────
import joblib

# Load saved model ONCE when server starts
try:
    trained_model = joblib.load("model.pkl")
    print("✅ Pre-trained model loaded from model.pkl")
except:
    trained_model = None
    print("❌ model.pkl not found - run train_model.py first!")

def predict_future(history):
    if trained_model is None:
        print("❌ No trained model available!")
        return []

    # Prepare input for inference
    X = np.array(range(len(history))).reshape(-1, 1)

    # Use pre-trained model — NO training here!
    predictions = []
    today = datetime.now()
    for i in range(1, 8):
        day_num   = len(history) - 1 + i
        predicted = int(trained_model.predict([[day_num]])[0])
        predictions.append({
            "date": (today + timedelta(days=i)).strftime("%b %d"),
            "aqi":  max(0, predicted)
        })
    return predictions

# ─────────────────────────────────────────
# ROUTE 1: Live pollution data
# ─────────────────────────────────────────
@app.route("/")
def home():
    return "VPIG Backend is running"

@app.route("/api/pollution")
def pollution_data():
    city = request.args.get("city", "delhi")
    data = fetch_waqi(city)
    if not data:
        return jsonify({"error": "City not found"}), 404
    iaqi = data.get("iaqi", {})
    aqi  = data.get("aqi", 0)
    return jsonify({
        "city":     data["city"]["name"],
        "aqi":      aqi,
        "pm25":     iaqi.get("pm25", {}).get("v", "--"),
        "pm10":     iaqi.get("pm10", {}).get("v", "--"),
        "co":       iaqi.get("co",   {}).get("v", "--"),
        "no2":      iaqi.get("no2",  {}).get("v", "--"),
        "so2":      iaqi.get("so2",  {}).get("v", "--"),
        "o3":       iaqi.get("o3",   {}).get("v", "--"),
        "severity": get_severity(aqi)
    })

# ─────────────────────────────────────────
# ROUTE 2: Historical trend + ML prediction
# ─────────────────────────────────────────
@app.route("/api/trend")
def trend_data():
    city    = request.args.get("city", "delhi")
    history = get_city_history(city)
    source  = "Kaggle Dataset (2015-2020)"

    if not history:
        data = fetch_waqi(city)
        if not data:
            return jsonify({"error": "City not found"}), 404
        base_aqi = data.get("aqi", 100)
        history  = []
        today    = datetime.now()
        for i in range(29, -1, -1):
            day   = today - timedelta(days=i)
            noise = np.random.uniform(-0.2, 0.2)
            history.append({
                "date": day.strftime("%b %d"),
                "aqi":  max(0, int(base_aqi * (1 + noise)))
            })
        source = "Live API (city not in dataset)"

    forecast = predict_future(history)

    return jsonify({
        "city":     city.title(),
        "source":   source,
        "history":  history,
        "forecast": forecast
    })

# ─────────────────────────────────────────
# ROUTE 3: City list from dataset
# ─────────────────────────────────────────
@app.route("/api/cities")
def city_list():
    if df is None:
        return jsonify(
            [])
    cities = sorted(list(set(r["City"] for r in df)))
    return jsonify(cities)

# ─────────────────────────────────────────
# ROUTE 4: Compare two cities
# ─────────────────────────────────────────
@app.route("/api/compare")
def compare_cities():
    city1 = request.args.get("city1", "Delhi")
    city2 = request.args.get("city2", "Mumbai")
    return jsonify({
        "city1": {"name": city1, "data": get_city_history(city1) or []},
        "city2": {"name": city2, "data": get_city_history(city2) or []}
    })

# ─────────────────────────────────────────
# ROUTE 5: Spread map
# ─────────────────────────────────────────
@app.route("/api/spread")
def spread_data():
    CITIES = {
        "Delhi":     {"lat": 28.6139, "lon": 77.2090},
        "Mumbai":    {"lat": 19.0760, "lon": 72.8777},
        "Bangalore": {"lat": 12.9716, "lon": 77.5946},
        "Chennai":   {"lat": 13.0827, "lon": 80.2707},
        "Kolkata":   {"lat": 22.5726, "lon": 88.3639},
        "Hyderabad": {"lat": 17.3850, "lon": 78.4867},
    }
    results = []
    for city_name, coords in CITIES.items():
        data = fetch_waqi(city_name)
        if data:
            aqi = data.get("aqi", 0)
            results.append({
                "city":     city_name,
                "lat":      coords["lat"],
                "lon":      coords["lon"],
                "aqi":      aqi,
                "severity": get_severity(aqi),
                "radius":   aqi * 80
            })
    return jsonify(results)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)