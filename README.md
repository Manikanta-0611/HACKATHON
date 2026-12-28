# Virtual Pollution Intelligence Grid

![Explore city air quality · Flask + Machine learning](docs/cover.svg)

A hackathon dashboard for exploring air quality across Indian cities. Pick a city to see current pollutant readings, compare its recorded AQI history with another city, or explore stations on a map.

**[Dashboard](HACKATHON/index.html) · [Flask API](backend/app.py) · [Training script](backend/train_model.py) · [Dataset](backend/city_day.csv)**

## What the charts mean

| View | Data behind it |
| --- | --- |
| Current conditions | The backend requests WAQI station readings. Flask also queries WeatherAPI for location and weather features. |
| City comparison | The API reads up to 30 dated observations per city from `city_day.csv`. |
| Trend chart | If a city lacks historical data, the backend simulates a series around a current reading. |
| Seven-day projection | A linear regression uses a row index as its input. It does not learn city-specific weather or emissions patterns. |

The trend and risk views are demonstrations. Simulated history and model output should be kept separate from measured observations when interpreting the charts.

## Set up a local demo

Use Python 3.11–3.13 in a virtual environment. From the project root run the following commands.

```sh
cd backend
python -m pip install -r requirements.txt
python train_model.py
```

Optional for station data. Copy [.env.example](backend/.env.example) to `backend/.env`. Set `WAQI_TOKEN` and `WEATHERAPI_KEY` to newly issued values, or supply them through the server environment. Never put them in browser code. Restart Flask after changing keys.

Run `python app.py` and open [the dashboard](http://127.0.0.1:5000/). Flask serves both the site and the API. The client loads Chart.js and Leaflet from CDNs. Without keys, the local dataset and trained model still work for supported cities. When the original keys are absent, city search, weather and modeled US AQI use [Open-Meteo](https://open-meteo.com/) and [CAMS](https://atmosphere.copernicus.eu/). Modeled estimates differ from station readings. The saved model requires scikit-learn 1.8.0.

Run `python -m unittest test_app` from the backend folder after training. The tests use mocked providers. For public hosting, limit access to the live endpoints and redact query strings in outbound HTTP logs.

## Explore the data

Start with [Delhi and Mumbai](http://127.0.0.1:5000/api/compare?city1=Delhi&city2=Mumbai). Compare the dates in the response with the [Delhi trend](http://127.0.0.1:5000/api/trend?city=Delhi). The last available dates in the CSV can be years earlier than the current station reading.
