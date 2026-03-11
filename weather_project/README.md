# WeatherScope

WeatherScope is a production-style, full-stack weather analytics platform built with FastAPI and Streamlit. It supports authentication, caching, scraping fallback, historical analysis, and rich visualizations.

## Features
- User registration and login with token-based auth
- Current weather, forecasts, and history
- Favorite city management
- Analytics (temperature trends, humidity & wind stats)
- Web scraping fallback (HTML parsing)
- Local persistence with SQLite
- Background updates for favorite cities

## Project Structure
```
weather_project/
  app/                # FastAPI app and config
  api/                # REST API routes
  services/           # Business logic
  models/             # Pydantic schemas
  database/           # SQLite data access
  scraper/            # HTML scraping
  frontend/           # Streamlit UI
  utils/              # Helpers and security
  data/               # SQLite database
```

## Setup

```bash
pip install -r requirements.txt
```

Optional environment variables:
- `WEATHERSCOPE_API_KEY` (OpenWeather API key; otherwise Open-Meteo is used)
- `WEATHERSCOPE_DB` (path to SQLite db)
- `WEATHERSCOPE_CACHE_TTL` (cache minutes)
- `WEATHERSCOPE_SECRET_KEY` (token signing secret)
- `WEATHERSCOPE_BACKGROUND_UPDATES` (true/false)
- `WEATHERSCOPE_BACKGROUND_INTERVAL` (minutes)

## Run the API
From `weather_project/`:
```bash
uvicorn app.main:app --reload --port 8000
```

## Run the Streamlit UI
From `weather_project/`:
```bash
streamlit run frontend/streamlit_app.py
```

## Example API Calls
```bash
curl http://localhost:8000/weather/current/Seattle
curl http://localhost:8000/weather/forecast/Seattle
```

Authenticated endpoints require a bearer token:
```bash
curl -H "Authorization: Bearer <TOKEN>" http://localhost:8000/analytics/temperature-trend?city=Seattle
```

## Notes
- Weather history is built from cached queries and optional backfill from Open-Meteo archive.
- Scraper fallback uses Timeanddate HTML parsing and can be disabled with `WEATHERSCOPE_SCRAPER_FALLBACK=false`.
- Background updates refresh favorite cities on a schedule.
