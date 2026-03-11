from __future__ import annotations

from typing import Iterable

import matplotlib.pyplot as plt
import plotly.express as px


def plot_temperature_trend(trend_points: Iterable[dict]) -> "px.Figure":
    dates = [point["date"] for point in trend_points]
    temps = [point["average_temp"] for point in trend_points]
    fig = px.line(x=dates, y=temps, markers=True, labels={"x": "Date", "y": "Avg Temp (C)"})
    fig.update_layout(title="Temperature Trend", template="plotly_white")
    return fig


def plot_humidity_scatter(records: Iterable[dict]) -> "px.Figure":
    timestamps = [record["timestamp"] for record in records]
    humidity = [record.get("humidity") for record in records]
    fig = px.scatter(x=timestamps, y=humidity, labels={"x": "Timestamp", "y": "Humidity (%)"})
    fig.update_layout(title="Humidity Over Time", template="plotly_white")
    return fig


def plot_precipitation_matplotlib(forecast_days: Iterable[dict]) -> plt.Figure:
    dates = [day["date"] for day in forecast_days]
    precip = [day.get("precipitation") for day in forecast_days]
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar(dates, precip, color="#2f6c8f")
    ax.set_title("Weekly Precipitation")
    ax.set_ylabel("Precipitation (mm)")
    ax.set_xlabel("Date")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    return fig
