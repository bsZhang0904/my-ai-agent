"""天气出行助手 MCP Server — 提供天气查询与路线规划工具。"""

from __future__ import annotations

import json
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("weather-travel-server")

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OSRM_ROUTE_URL = "https://router.project-osrm.org/route/v1/driving"


async def _geocode(city: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            GEOCODE_URL,
            params={"name": city, "count": 1, "language": "zh", "format": "json"},
        )
        resp.raise_for_status()
        data = resp.json()
    results = data.get("results") or []
    if not results:
        raise ValueError(f"未找到城市：{city}")
    place = results[0]
    return {
        "name": place.get("name"),
        "country": place.get("country"),
        "latitude": place.get("latitude"),
        "longitude": place.get("longitude"),
    }


@mcp.tool()
async def get_weather(city: str) -> str:
    """查询指定城市当前及未来 3 天天气预报（调用 Open-Meteo 免费 API）。"""
    location = await _geocode(city)
    lat, lon = location["latitude"], location["longitude"]

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "auto",
                "forecast_days": 3,
            },
        )
        resp.raise_for_status()
        forecast = resp.json()

    current = forecast.get("current", {})
    daily = forecast.get("daily", {})
    result = {
        "city": location["name"],
        "country": location.get("country"),
        "current": {
            "temperature_c": current.get("temperature_2m"),
            "humidity_percent": current.get("relative_humidity_2m"),
            "weather_code": current.get("weather_code"),
            "wind_speed_kmh": current.get("wind_speed_10m"),
        },
        "forecast_3_days": [
            {
                "date": daily.get("time", [None])[i],
                "max_temp_c": daily.get("temperature_2m_max", [None])[i],
                "min_temp_c": daily.get("temperature_2m_min", [None])[i],
                "precipitation_mm": daily.get("precipitation_sum", [None])[i],
                "weather_code": daily.get("weather_code", [None])[i],
            }
            for i in range(min(3, len(daily.get("time", []))))
        ],
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


@mcp.tool()
async def search_route(origin: str, destination: str, profile: str = "driving") -> str:
    """规划两地之间的驾车/步行路线（地理编码 + OSRM 开源路线服务）。

    Args:
        origin: 出发地城市或地点名称
        destination: 目的地城市或地点名称
        profile: 出行方式，driving（驾车）或 walking（步行）
    """
    if profile not in {"driving", "walking"}:
        raise ValueError("profile 仅支持 driving 或 walking")

    start = await _geocode(origin)
    end = await _geocode(destination)

    coords = f"{start['longitude']},{start['latitude']};{end['longitude']},{end['latitude']}"
    url = f"https://router.project-osrm.org/route/v1/{profile}/{coords}"

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(url, params={"overview": "false", "steps": "false"})
        resp.raise_for_status()
        route_data = resp.json()

    routes = route_data.get("routes") or []
    if not routes:
        raise ValueError(f"无法规划从 {origin} 到 {destination} 的路线")

    best = routes[0]
    distance_km = round(best.get("distance", 0) / 1000, 2)
    duration_min = round(best.get("duration", 0) / 60, 1)

    result = {
        "origin": start["name"],
        "destination": end["name"],
        "profile": profile,
        "distance_km": distance_km,
        "duration_minutes": duration_min,
        "summary": f"从 {start['name']} 到 {end['name']}，约 {distance_km} 公里，预计 {duration_min} 分钟",
    }
    return json.dumps(result, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
