/***********************
 PAGE SWITCH
************************/
function showPage(pageId) {
  document.querySelectorAll(".page").forEach(page => {
    page.classList.remove("active");
  });
  document.getElementById(pageId).classList.add("active");

  if (pageId === "graphPage" && !trendChartInstance) getAirQualityGraph();
  // Load spread map when map page opens
  if (pageId === "mapPage") {
  setTimeout(() => {
    map.invalidateSize();
    loadSpreadMap();
  }, 300);
}
}

/***********************
 MAP
************************/
const map = L.map("map").setView([22.5, 78.9], 5);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png").addTo(map);
let mapLayersLoaded = false;

/***********************
 SPREAD MAP (multi-city circles)
************************/
async function loadSpreadMap() {
  if (mapLayersLoaded) return; // don't reload every time
  try {
    const res  = await fetch("/api/spread");
    const data = await res.json();

    if (!res.ok) return;
    function aqiColor(aqi) {
      if (aqi <= 50)  return "#1dd1a1";
      if (aqi <= 100) return "#feca57";
      if (aqi <= 150) return "#ff9f43";
      return "#ff6b6b";
    }

    data.forEach(city => {
      L.circle([city.lat, city.lon], {
        color:       aqiColor(city.aqi),
        fillColor:   aqiColor(city.aqi),
        fillOpacity: 0.4,
        radius:      city.radius
      })
      .addTo(map)
      .bindPopup(`
        <b>${city.city}</b><br>
        AQI: <b>${city.aqi}</b><br>
        Status: ${city.severity}
      `);
    });

    mapLayersLoaded = true;
  } catch (err) {
    console.error("Spread map error:", err);
  }
}

/***********************
 HISTORICAL DASHBOARD TREND
************************/
async function loadDashboardTrend() {
  const chart = document.getElementById("trendChart");
  try {
    const response = await fetch("/api/trend?city=Delhi");
    if (!response.ok) throw new Error("Missing history");
    const { history, source } = await response.json();
    const week = history.slice(-7);
    new Chart(chart, {
      type: "line",
      data: {
        labels: week.map(day => day.date),
        datasets: [{ label: `Delhi AQI · ${source}`, data: week.map(day => day.aqi),
                     borderColor: "#1dd1a1", tension: 0.4 }]
      },
      options: { color: "white" }
    });
  } catch {
    chart.replaceWith("Historical trend unavailable.");
  }
}

/***********************
 LIVE POLLUTION FROM BACKEND
************************/
async function fetchBackendPollution(city = "delhi") {
  try {
    const res  = await fetch(`/api/pollution?city=${encodeURIComponent(city)}`);
    const data = await res.json();

    if (!res.ok) {
      document.getElementById("aqiStatus").innerText = data.error || "Live AQI unavailable";
      return;
    }

    const unit = data.source === "WAQI" ? "AQI" : "µg/m³";
    document.getElementById("aqiSource").textContent = data.source;
    document.querySelectorAll(".pollutant-value small").forEach(label => { label.textContent = unit; });
    // Dashboard cards
    document.getElementById("pm25").innerText = data.pm25 + " " + unit;
    document.getElementById("co2").innerText  = data.co   + " " + unit;
    document.getElementById("no2").innerText  = data.no2  + " " + unit;

    // Home pollutant cards
    document.getElementById("pm25Card").innerText = data.pm25;
    document.getElementById("pm10Card").innerText = data.pm10;
    document.getElementById("coCard").innerText   = data.co;
    document.getElementById("no2Card").innerText  = data.no2;
    document.getElementById("so2Card").innerText  = data.so2;
    document.getElementById("o3Card").innerText   = data.o3;

    // AQI
    document.getElementById("aqiValue").innerText  = data.aqi;
    document.getElementById("aqiStatus").innerText = data.severity;

    // Severity badge
    const sev = document.getElementById("severityLevel");
    sev.innerText = data.severity;
    sev.className = data.severity.toLowerCase().replace(/ /g, "-");

  } catch (err) {
    console.error("Backend error:", err);
  }
}

/***********************
 LOAD CITY DROPDOWN FROM DATASET
************************/
async function loadCityDropdown() {
  try {
    const res    = await fetch("/api/cities");
    const cities = await res.json();

    // Fill graphPage city input as datalist
    let datalist = document.getElementById("cityDatalist");
    if (!datalist) {
      datalist = document.createElement("datalist");
      datalist.id = "cityDatalist";
      document.body.appendChild(datalist);
    }
    cities.forEach(city => {
      const opt = document.createElement("option");
      opt.value = city;
      datalist.appendChild(opt);
    });

    // Attach datalist to graph input
    const graphInput = document.getElementById("graphCityInput");
    if (graphInput) graphInput.setAttribute("list", "cityDatalist");

  } catch (err) {
    console.error("City dropdown error:", err);
  }
}

/***********************
 AIR QUALITY GRAPH + ML FORECAST
 Uses real Kaggle dataset from backend
************************/
let trendChartInstance;

async function getAirQualityGraph() {
  const city = document.getElementById("graphCityInput").value.trim() || "Delhi";

  try {
    const res  = await fetch(`/api/trend?city=${encodeURIComponent(city)}`);
    const data = await res.json();

    if (data.error) {
      alert(data.error);
      return;
    }

    const week = data.history.slice(-7);
    document.getElementById("graphCity").textContent = data.city;
    document.getElementById("graphSource").textContent = data.source;
    document.getElementById("graphLatest").textContent = week.at(-1).aqi;
    document.getElementById("graphMean").textContent =
      (week.reduce((sum, day) => sum + day.aqi, 0) / week.length).toFixed(1);

    const historyLabels  = data.history.map(d => d.date);
    const forecastLabels = data.forecast.map(d => "📈 " + d.date);
    const allLabels      = [...historyLabels, ...forecastLabels];

    // ML predicted line starts from last history point
    const mlData = [
      ...Array(data.history.length - 1).fill(null),
      data.history.at(-1).aqi,
      ...data.forecast.map(d => d.aqi)
    ];

    if (trendChartInstance) trendChartInstance.destroy();

    trendChartInstance = new Chart(document.getElementById("pollutionChart"), {
      type: "line",
      data: {
        labels: allLabels,
        datasets: [
          {
            label: `${data.city} Historical AQI (${data.source})`,
            data:  data.history.map(d => d.aqi),
            borderColor: "#1dd1a1",
            backgroundColor: "rgba(29,209,161,0.1)",
            tension: 0.4,
            fill: true,
            pointRadius: 4
          },
          {
            label: "Demo projection · global training data",
            data:  mlData,
            borderColor: "#ff6b6b",
            borderDash: [6, 3],
            tension: 0.4,
            fill: false,
            pointRadius: 4
          }
        ]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { labels: { color: "white" } },
          tooltip: { mode: "index", intersect: false }
        },
        scales: {
          x: { ticks: { color: "white" }, grid: { color: "rgba(255,255,255,0.05)" } },
          y: {
            ticks: { color: "white" },
            grid:  { color: "rgba(255,255,255,0.05)" },
            title: { display: true, text: "AQI", color: "white" }
          }
        }
      }
    });

  } catch (err) {
    console.error("Graph error:", err);
  }
}

/***********************
 WEATHER
************************/
const cityInput      = document.getElementById("cityInput");
const suggestionsBox = document.getElementById("suggestions");

cityInput.addEventListener("input", async () => {
  const q = cityInput.value.trim();
  suggestionsBox.replaceChildren();
  suggestionsBox.style.display = "none";
  if (q.length < 2) return;

  const res  = await fetch(`/api/weather/search?q=${encodeURIComponent(q)}`);
  const data = await res.json();

  if (cityInput.value.trim() !== q) return;
  if (!res.ok) {
    suggestionsBox.textContent = data.error || "Weather unavailable";
    suggestionsBox.style.display = "block";
    return;
  }
  suggestionsBox.innerHTML = "";
  suggestionsBox.style.display = "block";

  data.forEach(c => {
    const div     = document.createElement("div");
    div.innerText = `${c.name}, ${c.country}`;
    div.onclick   = () => getWeather(c.name);
    suggestionsBox.appendChild(div);
  });
});

async function getWeather(city) {
  const res  = await fetch(`/api/weather/current?q=${encodeURIComponent(city)}`);
  const data = await res.json();

  if (!res.ok) return alert(data.error || "Weather unavailable");
  document.getElementById("weatherInfo").style.display = "block";
  document.getElementById("cityName").innerText        = `${data.location.name}, ${data.location.country}`;
  document.getElementById("temperature").innerText     = data.current.temp_c + "°C";
  document.getElementById("condition").innerText       = data.current.condition.text;
  document.getElementById("humidity").innerText        = data.current.humidity + "%";
  document.getElementById("wind").innerText            = data.current.wind_kph + " kph";
  const icon = document.getElementById("weatherIcon");
  icon.hidden = !data.current.condition.icon;
  if (!icon.hidden) icon.src = "https:" + data.current.condition.icon;

  suggestionsBox.style.display = "none";
}

/***********************
 HEALTH AQI PREDICTOR
************************/
let healthChart;

async function getAQI() {
  const city   = document.getElementById("healthCityInput").value.trim();
  const age    = parseInt(document.getElementById("ageInput").value);
  const asthma = document.getElementById("asthmaInput").value;

  if (!city || isNaN(age)) {
    alert("Please enter all details");
    return;
  }

  const res  = await fetch(`/api/weather/current?q=${encodeURIComponent(city)}&aqi=yes`);
  const data = await res.json();
  if (!res.ok || !data.current?.air_quality) return alert(data.error || "Air quality unavailable");
  const air  = data.current.air_quality;

  let risk = air["us-epa-index"] * 20;
  if (age < 12 || age > 60) risk += 15;
  if (asthma === "yes")     risk += 20;
  if (risk > 100)           risk  = 100;

  document.getElementById("resultCard").style.display = "block";
  document.getElementById("riskScore").innerText      = risk + "/100 · illustrative score";

  document.getElementById("healthAdvice").innerText =
    "This demo score is not a probability of illness. Check local air-quality guidance.";

  if (healthChart) healthChart.destroy();
  healthChart = new Chart(document.getElementById("aqiChart"), {
    type: "bar",
    data: {
      labels: ["PM2.5", "PM10", "CO", "NO2", "O3", "SO2"],
      datasets: [{
        label: "Pollutant Levels",
        data:  [air.pm2_5, air.pm10, air.co, air.no2, air.o3, air.so2],
        backgroundColor: [
          "#ff6b6b","#feca57","#ff9f43","#1dd1a1","#54a0ff","#a29bfe"
        ]
      }]
    },
    options: {
      plugins: { legend: { labels: { color: "white" } } },
      scales: {
        x: { ticks: { color: "white" } },
        y: { ticks: { color: "white" } }
      }
    }
  });
}

/***********************
 INIT — runs on page load
************************/
fetchBackendPollution();
loadDashboardTrend();
loadCityDropdown();
loadSpreadMap();
setInterval(fetchBackendPollution, 30000);