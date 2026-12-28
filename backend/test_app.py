import os
import unittest
from unittest.mock import patch
import requests

from app import app


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        env = patch.dict(os.environ, WAQI_TOKEN="fake-station-key", WEATHERAPI_KEY="fake-weather-key")
        env.start()
        self.addCleanup(env.stop)
        outgoing = patch("app.requests.get")
        self.fetch = outgoing.start()
        self.addCleanup(outgoing.stop)
        self.fetch.return_value.status_code = 200

    def test_local_site(self):
        for path in ("/", "/script.js", "/style.css"):
            with self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(b"fake-weather-key", response.data)
                self.assertNotIn(b"api.weatherapi.com", response.data)
        self.assertEqual(self.client.get("/.env").status_code, 404)
        self.assertIn("Delhi", self.client.get("/api/cities").json)
        trend = self.client.get("/api/trend?city=Delhi").json
        self.assertEqual(len(trend["history"]), 30)
        self.assertEqual(len(trend["forecast"]), 7)
        self.assertTrue(self.client.get("/api/compare").json["city2"]["data"])
        self.fetch.assert_not_called()

    def test_no_credentials(self):
        os.environ.pop("WAQI_TOKEN")
        os.environ.pop("WEATHERAPI_KEY")
        self.fetch.return_value.json.side_effect = [
            {"results":[{"name":"Delhi","latitude":28.6,"longitude":77.2}]},
            {"current":{"temperature_2m":24,"weather_code":0}},
            {"current":{"us_aqi":74,"pm2_5":15}},
            [{"current":{"us_aqi":74}} for _ in range(6)]
        ]
        current = self.client.get("/api/weather/current?q=Delhi&aqi=yes").json["current"]
        self.assertEqual(current["temp_c"], 24)
        self.assertEqual(current["air_quality"]["us-epa-index"], 2)
        self.assertEqual(len(self.client.get("/api/spread").json), 6)

    def test_weather(self):
        self.fetch.return_value.json.return_value = [{"name": "Delhi"}]
        self.assertEqual(self.client.get("/api/weather/search?q=Del").json[0]["name"], "Delhi")
        self.fetch.return_value.json.return_value = {
            "location": {"name": "New Delhi"}, "current": {"air_quality": {"us-epa-index": 2}}
        }
        result = self.client.get("/api/weather/current?q=New%20Delhi&aqi=yes")
        self.assertEqual(result.json["current"]["air_quality"]["us-epa-index"], 2)
        self.assertEqual(self.fetch.call_args.kwargs["params"],
                         {"key": "fake-weather-key", "q": "New Delhi", "aqi": "yes"})
        self.assertNotIn(b"fake-weather-key", result.data)
        self.assertEqual(self.client.get("/api/weather/current?q=").status_code, 400)

    def test_pollution(self):
        self.fetch.return_value.json.return_value = {
            "status": "ok", "data": {"city": {"name": "Delhi"}, "aqi": 74, "iaqi": {"pm25": {"v": 20}}}
        }
        response = self.client.get("/api/pollution?city=Delhi")
        self.assertEqual(response.json["pm25"], 20)
        self.assertEqual(self.fetch.call_args.kwargs["params"], {"token": "fake-station-key"})
        self.assertEqual(len(self.client.get("/api/spread").json), 6)

    def test_provider_errors(self):
        self.fetch.side_effect = requests.Timeout("private request: fake-weather-key")
        result = self.client.get("/api/weather/current?q=Delhi")
        self.assertEqual(result.status_code, 502)
        self.assertNotIn(b"fake-weather-key", result.data)
