from __future__ import annotations

from typing import Any, Optional
from urllib.parse import quote

import streamlit as st

from frontend.charts import plot_humidity_scatter, plot_precipitation_matplotlib, plot_temperature_trend
from utils.helpers import suggest_cities


def render_home(api_client: Any) -> None:
    st.title("WeatherScope")
    st.write("A full-stack weather analytics platform with caching, scraping fallback, and visual insights.")

    if api_client.token:
        favorites = api_client.get("/users/favorites")
        if favorites["ok"]:
            count = len(favorites["data"].get("cities", []))
            st.metric("Favorite Cities", count)
        recent = api_client.get("/analytics/recent-cities")
        if recent["ok"]:
            st.write("Recently refreshed cities:")
            st.write(", ".join(recent["data"]) or "No recent refresh activity.")
    else:
        st.info("Log in to manage favorites, access analytics, and unlock the full dashboard.")


def _encode_city(city: str) -> str:
    return quote(city.strip(), safe="")


def render_search(api_client: Any) -> None:
    st.header("Search Weather")
    query = st.text_input("City", placeholder="Start typing a city name")
    city = query
    suggestions = suggest_cities(query)
    if suggestions:
        city = st.selectbox("Suggestions", options=suggestions, index=0)

    if st.button("Search", type="primary") and city:
        city_param = _encode_city(city)
        current = api_client.get(f"/weather/current/{city_param}")
        if current["ok"]:
            data = current["data"]
            st.subheader(f"Current Weather - {data['city']}")
            cols = st.columns(3)
            cols[0].metric("Temperature (C)", data.get("temperature"))
            cols[1].metric("Humidity (%)", data.get("humidity"))
            cols[2].metric("Wind Speed", data.get("wind_speed"))
            if data.get("alert"):
                st.warning(data["alert"])

            forecast = api_client.get(f"/weather/forecast/{city_param}")
            if forecast["ok"]:
                st.subheader("7-Day Forecast")
                st.dataframe(forecast["data"]["days"], use_container_width=True)
                fig = plot_precipitation_matplotlib(forecast["data"]["days"])
                st.pyplot(fig)

            if api_client.token:
                if st.button("Add to Favorites"):
                    result = api_client.post("/users/favorites", json={"city": city})
                    if result["ok"]:
                        st.success("Added to favorites")
                    else:
                        st.error(result["error"])
        else:
            st.error(current["error"])


def render_favorites(api_client: Any) -> None:
    st.header("Favorites")
    if not api_client.token:
        st.info("Log in to access favorites.")
        return

    favorites = api_client.get("/users/favorites")
    if not favorites["ok"]:
        st.error(favorites["error"])
        return

    cities = favorites["data"].get("cities", [])
    if not cities:
        st.write("No favorite cities yet.")
        return

    for city in cities:
        with st.container(border=True):
            st.subheader(city)
            city_param = _encode_city(city)
            current = api_client.get(f"/weather/current/{city_param}")
            if current["ok"]:
                data = current["data"]
                cols = st.columns(3)
                cols[0].metric("Temperature (C)", data.get("temperature"))
                cols[1].metric("Humidity (%)", data.get("humidity"))
                cols[2].metric("Wind Speed", data.get("wind_speed"))
            remove_key = f"remove_{city}"
            if st.button("Remove", key=remove_key):
                result = api_client.delete("/users/favorites", json={"city": city})
                if result["ok"]:
                    st.success("Removed")
                else:
                    st.error(result["error"])


def render_analytics(api_client: Any) -> None:
    st.header("Weather Analytics")
    if not api_client.token:
        st.info("Log in to access analytics.")
        return

    city = st.text_input("City for analytics", key="analytics_city")
    days = st.slider("Days", min_value=3, max_value=30, value=7)

    if st.button("Run Analytics") and city:
        trend = api_client.get("/analytics/temperature-trend", params={"city": city, "days": days})
        history = api_client.get(f"/weather/history/{_encode_city(city)}", params={"days": days})
        humidity = api_client.get("/analytics/humidity-stats", params={"city": city, "days": days})

        if trend["ok"]:
            fig = plot_temperature_trend(trend["data"])
            st.plotly_chart(fig, use_container_width=True)
        if history["ok"]:
            fig = plot_humidity_scatter(history["data"]["records"])
            st.plotly_chart(fig, use_container_width=True)
        if humidity["ok"]:
            st.write("Humidity Stats", humidity["data"])


def render_admin(api_client: Any) -> None:
    st.header("Admin Panel")
    if not api_client.token:
        st.info("Log in to access admin tools.")
        return

    city = st.text_input("Force refresh city", key="admin_city")
    if st.button("Force Refresh") and city:
        result = api_client.get(
            f"/weather/current/{_encode_city(city)}",
            params={"force_refresh": True},
        )
        if result["ok"]:
            st.success(f"Refreshed {city}")
        else:
            st.error(result["error"])

    recent = api_client.get("/analytics/recent-cities")
    if recent["ok"]:
        st.write("Recently updated cities:")
        st.write(", ".join(recent["data"]) or "No recent updates.")
