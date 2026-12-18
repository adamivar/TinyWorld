# TinyWorld

A 3D globe that shows what is happening on Earth right now, built to run as a screensaver.

TinyWorld is a single web page (Three.js / WebGL) that pulls live data from free public APIs and draws it on a stylized, spinning globe.

![TinyWorld globe](screenshots/globe.jpg)

| Close-up: rivers, roads, ships and cities | Live wildfires (NASA FIRMS) and planes |
|---|---|
| ![Close-up](screenshots/closeup.jpg) | ![Wildfires](screenshots/wildfires.jpg) |

## What it shows

- **Natural events:** earthquakes (USGS), volcano alerts (USGS), wildfires (NASA FIRMS), hurricanes and forecast cones (NOAA NHC), tsunami warnings (tsunami.gov)
- **Space:** satellites (CelesTrak + satellite.js), fireballs (NASA JPL), planet and moon positions (JPL Horizons), live images of the Sun (NASA SDO)
- **Earth imagery and weather:** daily satellite imagery (NASA GIBS), weather data (Open-Meteo)
- **Geography:** country and state borders, rivers, ocean depth (NOAA ETOPO1), shipping and traffic routes

## How it works

- `index.html` – the whole app: rendering, data polling and caching.
- `server.py` – a small local server (Python standard library only). It serves the page on `127.0.0.1:8765` and relays a short allow-list of data feeds that don't let web pages read them directly (no CORS). Answers are cached in memory or on disk to respect each provider's rate limits.
- `saver.html` – a full-screen wrapper used for screensaver mode.
- `build/` – Python scripts used to make the cartoon-style Earth and sky textures.

## Run it

1. Install Python 3.8 or newer.
2. Optional, for wildfires: get a free MAP_KEY from [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/map_key/), copy `firms-key.example.txt` to `firms-key.txt`, and paste the key into it.
3. Double-click `start-tinyworld-server.bat` (or run `py server.py`).
4. Open http://127.0.0.1:8765 in a browser.

## Data sources

All data comes from free public services: USGS, NASA (FIRMS, GIBS, JPL, SDO), NOAA (NHC, ETOPO1), tsunami.gov, CelesTrak, Open-Meteo, plus world-atlas and us-atlas map outlines.

Built with AI-assisted development (Claude).
