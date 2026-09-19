import requests
from config import WEATHER_API_KEY, CITY, COUNTRY

def get_current_weather():
    if not WEATHER_API_KEY:
        return {"summary": "Weather unavailable: API key not configured."}

    try:
        url = "https://api.openweathermap.org/data/2.5/weather"
        params = {
            "q": f"{CITY},{COUNTRY}",
            "appid": WEATHER_API_KEY,
            "units": "metric",
        }
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        if response.status_code != 200:
            return f"Weather unavailable: {data.get('message', 'Unknown error')}"

        temp = data["main"]["temp"]
        feels_like = data["main"]["feels_like"]
        humidity = data["main"]["humidity"]
        description = data["weather"][0]["description"].title()
        wind = data["wind"]["speed"]
        city = data["name"]

        return {
            "city": city,
            "temp": temp,
            "feels_like": feels_like,
            "humidity": humidity,
            "description": description,
            "wind": wind,
            "summary": (
                f"{city}: {temp:.0f}°C — {description}. "
                f"Feels like {feels_like:.0f}°C. "
                f"Humidity {humidity}%. "
                f"Wind {wind}m/s."
            ),
        }
    except requests.exceptions.RequestException as req_err:
        return {"summary": f"Weather unavailable: {req_err}"}


def get_forecast():
    if not WEATHER_API_KEY:
        return "Forecast unavailable: API key not configured."

    try:
        url = "https://api.openweathermap.org/data/2.5/forecast"
        params = {
            "q": f"{CITY},{COUNTRY}",
            "appid": WEATHER_API_KEY,
            "units": "metric",
            "cnt": 8,
        }
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        if response.status_code != 200:
            return "Forecast unavailable."

        result = "3-Day Forecast:\n"
        seen = set()

        for item in data["list"]:
            date = item["dt_txt"].split(" ")[0]
            if date not in seen:
                seen.add(date)
                temp = item["main"]["temp"]
                desc = item["weather"][0]["description"].title()
                result += f"→ {date}: {temp:.0f}°C — {desc}\n"
            if len(seen) >= 3:
                break

        return result
    except requests.exceptions.RequestException as req_err:
        return f"Forecast unavailable: {req_err}"