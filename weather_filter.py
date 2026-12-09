# The following code was developed with the assistance of OpenAI's ChatGPT.
from datetime import datetime, timezone, timedelta

import openmeteo_requests
import requests_cache
from retry_requests import retry
from zoneinfo import ZoneInfo
import pandas 
import streamlit as st
import altair as alt


cache_session = requests_cache.CachedSession(
    ".cache",
    expire_after=3600
)

retry_session = retry(
    cache_session,
    retries=5,
    backoff_factor=0.2
)

openmeteo = openmeteo_requests.Client(
    session=retry_session
)
#openmeteo connection and data loading, cache remains active for 3600s, -> 1h


def get_weather_forecast(latitude, longitude):

    forecasts = get_weather_forecasts_batch([
        {
            "latitude": latitude,
            "longitude": longitude
        }
    ])
#taking the coordinates that get selected through the route starting points 
    return forecasts[0]


def get_weather_forecasts_batch(hikes):

    if not hikes:
        return []

    url = "https://api.open-meteo.com/v1/forecast"

    latitudes = [hike["latitude"] for hike in hikes]
    longitudes = [hike["longitude"] for hike in hikes]
#lists for parameters with coordinate pairs being in the same place 
    params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "daily": [
            "rain_sum",
            "temperature_2m_max",
            "temperature_2m_min"
        ],
        "hourly": ["temperature_2m"],
        "forecast_days": 7,
        "timezone": "Europe/Zurich"
    }# all the parameters needed for future data, rain sum, t2m_max and min for the filtering and hourly temp for temperature diagram

    try:
        responses = openmeteo.weather_api(
            url,
            params=params
        )

    except Exception as error:
        raise RuntimeError(
            "Weather data could not be retrieved. "
            "Please try again later."
        ) from error
#if error: print that text
    all_forecasts = []

    zurich = ZoneInfo("Europe/Zurich") #timezone logic

    for response in responses:
        daily = response.Daily()
        hourly = response.Hourly()
        hourly_by_date = {}
#making use of the needed parameters and loading in data 
        if hourly is not None and hourly.VariablesLength() > 0:
            temp_h_values = hourly.Variables(0).ValuesAsNumpy()

            for i, temperature in enumerate(temp_h_values):
                local_time = datetime.fromtimestamp(
                    hourly.Time() + i * hourly.Interval(),
                    tz=zurich,
                )
                day_key = local_time.date().isoformat()

                hourly_by_date.setdefault(day_key, []).append({
                    "time": local_time.strftime("%H:%M %Z"),
                    "temperature": float(temperature),
                })
#data formatting for temp chart. 
        rain_values = daily.Variables(0).ValuesAsNumpy()
        max_values = daily.Variables(1).ValuesAsNumpy()
        min_values = daily.Variables(2).ValuesAsNumpy()
#values for filters
        forecast = []

        for i in range(len(rain_values)):
            forecast_date = (
                datetime.fromtimestamp(
                    daily.Time() + i * daily.Interval(),
                    tz=timezone.utc,
                )
                + timedelta(seconds=response.UtcOffsetSeconds())
            ).date().isoformat()

            forecast.append({
                "date": forecast_date,
                "rain_mm": float(rain_values[i]),
                "temperature_max": float(max_values[i]),
                "temperature_min": float(min_values[i]),
                "hourly_temperature": hourly_by_date.get(forecast_date, []),
            })
#putting values into forecast 
        all_forecasts.append(forecast)
    return all_forecasts


#Weathercheck
def check_weather(day,max_rain,min_temperature,max_temperature):

    if day["rain_mm"] > max_rain:
        return False

    if day["temperature_min"] < min_temperature:
        return False

    if day["temperature_max"] > max_temperature:
        return False

    return True
#pretty self explainatory, it checks the uesr selected max values against the routes later 


def check_weather_for_date(forecast,selected_date,max_rain,min_temperature,max_temperature):

    for day in forecast:

        if day["date"] == str(selected_date):

            return check_weather(day,max_rain,min_temperature,max_temperature)

    return False
    #checks if it can find the forecast for a specific date 


def filter_hikes_by_weather(hikes,selected_date,max_rain,min_temperature,max_temperature):
    # filter function for weather 
    suitable_hikes = []
#create list for end 
    valid_hikes = [
        hike for hike in hikes
        if hike.get("latitude") is not None
        and hike.get("longitude") is not None
    ]
#only takes hikes with coordinates
    batch_size = 20

    for start_index in range(
        0,
        len(valid_hikes),
        batch_size
    ):

        batch = valid_hikes[
            start_index:start_index + batch_size
        ]

        all_forecasts = get_weather_forecasts_batch(
            batch
        )

        for hike, forecast in zip(
            batch,
            all_forecasts
        ):

            matching_day = next(
                (
                    day for day in forecast
                    if day["date"] == str(selected_date)
                ),
                None
            )

            if matching_day is None:
                continue

            suitable = check_weather(
                matching_day,
                max_rain,
                min_temperature,
                max_temperature
            )

            if suitable:

                # Wetterdaten zusätzlich speichern
                hike_with_weather = hike.copy()
                        #copy to be able to change it without messing anything up
                hike_with_weather["weather"] = matching_day

                hike_with_weather["weather_forecast"] = forecast

                suitable_hikes.append(
                    hike_with_weather
                )

    return suitable_hikes


#start of test part 

if __name__ == "__main__":

    import json
    from pathlib import Path

    data_path = Path(__file__).resolve().parent / "hikes_data.json"

    with data_path.open("r", encoding="utf-8") as file:
        hikes = json.load(file)
#file linking
    test_hikes = hikes[:40]

    suitable_hikes = filter_hikes_by_weather(
        hikes=test_hikes,
        selected_date=datetime.now().date(),
        max_rain=2,
        min_temperature=5,
        max_temperature=25
    )
 
    print("Number of tested hikes:", len(test_hikes))
    print("Number of suitable hikes:", len(suitable_hikes))
#end of test 
    for hike in suitable_hikes:

        print("---------------------------")
        print("Hike:", hike.get("name"))

        weather = hike["weather"]

        print("Date:", weather["date"])
        print("Rain:", weather["rain_mm"], "mm")
        print(
            "Minimum temperature:",
            weather["temperature_min"],
            "°C"
        )
        print(
            "Maximum temperature:",
            weather["temperature_max"],
            "°C"
        )
#shows temperature data in all the hikes 


def show_temperature_chart(forecast):
    deef = pandas.DataFrame(forecast)
#creates a dataframe for the forecast to be displayed, just like in the streamlit demo app from excercise w~4 i think 
    chart = (
        alt.Chart(deef)
        .mark_line(color="#28705A",strokeWidth=2,point={"size": 90, "filled": True})
        .encode(
            x=alt.X("time:O", title="Time", sort=None),
            y=alt.Y("temperature:Q", title="Temperature (°C)"),
        )
        .properties(height=400, background="#F4F2EC")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor="#405249",
            titleColor="#24372E",
            gridColor="#F4F2EC",
        )
    )

    st.altair_chart(chart, use_container_width=True, theme=None)
