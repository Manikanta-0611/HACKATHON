# Virtual Pollution Intelligence Grid

![Explore city air quality · Flask + Machine learning](docs/cover.svg)

A hackathon dashboard for exploring air quality across Indian cities. Pick a city to see current pollutant readings, compare its recorded AQI history with another city, or explore stations on a map.

**[Dashboard](HACKATHON/index.html) · [Flask API](backend/app.py) · [Training script](backend/train_model.py) · [Dataset](backend/city_day.csv)**

## What the charts mean

| View | Data behind it |
| --- | --- |
| Current conditions | The backend requests WAQI station readings. The browser also uses WeatherAPI for location and weather features. |
| City comparison | The API reads up to 30 dated observations per city from `city_day.csv`. |
| Trend chart | If a city lacks historical data, the backend simulates a series around a current reading. |
| Seven-day projection | A linear regression uses a row index as its input. It does not learn city-specific weather or emissions patterns. |

The trend and risk views are demonstrations. Simulated history and model output should be kept separate from measured observations when interpreting the charts.

## Set up a local demo

Use Python 3 in a virtual environment. Run these commands from the repository root. The app imports three packages beyond those listed in `requirements.txt`.

```sh
cd backend
python -m pip install -r requirements.txt requests scikit-learn joblib
python train_model.py
```

Training creates a local `model.pkl` from the included CSV. Keep the backend terminal in this directory so Flask can load the model.

1. In [app.py](backend/app.py), change `CSV_PATH` to `"city_day.csv"` so the server reads the bundled data.
2. Configure your own WAQI token for `WAQI_TOKEN` and a WeatherAPI key for `apiKey` in [script.js](HACKATHON/script.js). Keep local values out of commits. Move provider calls that require secrets behind the backend before hosting.
3. Start the API with `python app.py`. Visit [the city list](http://127.0.0.1:5000/api/cities) and check that it contains cities. An empty list usually means the CSV did not load.
4. From a second terminal at the repository root, serve the frontend.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory HACKATHON
```

Open [the dashboard](http://127.0.0.1:8000/). The frontend expects Flask on port 5000 and loads Chart.js and Leaflet from CDNs.

## Explore the data

Start with [Delhi and Mumbai](http://127.0.0.1:5000/api/compare?city1=Delhi&city2=Mumbai). Compare the dates in the response with the [Delhi trend](http://127.0.0.1:5000/api/trend?city=Delhi). The last available dates in the CSV can be years earlier than the current station reading.
