import streamlit as st
import base64
import json
import math
from pathlib import Path
from datetime import date, timedelta #neu für wetter filter 
from weather_filter import show_temperature_chart
from PIL import Image, ImageOps
import os

import streamlit as st

from hikingfilters import filter_hikes
from weather_filter import filter_hikes_by_weather #neu für wetter filter 
from car_routes import filter_hikes_by_car  #neu auto filter
from predict_endurance import predict_endurance

BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "images"

st.set_page_config(
    page_title="Swiss Hiking Matcher",
    page_icon="🥾",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def image_data_uri(path: Path) -> str:
    """Encode a local image for a CSS background (no external hosting needed)."""
    mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


@st.cache_data

def load_hikes():
    with (BASE_DIR / "hikes_data.json").open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError("hikes_data.json must contain a list of hikes.")
    return data


try:
    hikes = load_hikes()
except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
    st.error(f"Could not load hikes_data.json: {exc}")
    st.stop()

# The existing filter excludes incomplete hikes. Use the same criterion for UI limits.
required_fields = (
    "distance_km", "ascent_m", "descent_m", "duration_min",
    "technical_difficulty"
)
valid_hikes = [
    hike for hike in hikes
    if isinstance(hike, dict)
    and all(hike.get(field) is not None for field in required_fields)
]


def maximum_for(field: str, step: int, fallback: int) -> int:
    values = [h[field] for h in valid_hikes if isinstance(h[field], (int, float))]
    if not values:
        return fallback
    return max(step, int(math.ceil(max(values) / step) * step))


max_distance_limit = maximum_for("distance_km", 10, 100)
max_ascent_limit = maximum_for("ascent_m", 100, 4000)
max_descent_limit = maximum_for("descent_m", 100, 4000)
max_duration_hours = max(1, int(math.ceil(maximum_for("duration_min", 60, 720) / 60)))

hero_path = IMAGES_DIR / "Panoramabild_Header.jpeg"
hero_style = (
    f"background-image: linear-gradient(90deg, rgba(19,38,31,.75), rgba(19,38,31,.18)), "
    f"url('{image_data_uri(hero_path)}');"
    if hero_path.is_file()
    else "background:linear-gradient(120deg,#213d32,#71836d);"
)

st.markdown("""
<style>
.stApp { background: #f4f2ec; color: #24382d; }
.block-container { max-width: 1320px; padding-top: 1.2rem; padding-bottom: 4rem; }
#MainMenu, footer { visibility: hidden; }
.hero { min-height: 315px; background-position: center 47%; background-size: cover;
  border-radius: 20px; display: flex; align-items: center; justify-content: center;
  text-align: center; padding: 3rem 1rem; box-shadow: 0 12px 30px rgba(24,43,33,.12); }
.hero-content { border: 1px solid rgba(255,255,255,.38); background: rgba(20,38,31,.42);
  border-radius: 16px; padding: 1.4rem 2.6rem; backdrop-filter: blur(3px); }
.hero h1 { color: white; font-size: clamp(2rem, 4vw, 3.6rem); margin: 0; line-height: 1.1; }
.hero p { color: #f4f3ed; font-size: 1.1rem; margin: .7rem 0 0; }
.intro { padding: 1.5rem 0 .8rem; }
.intro h2 { font-size: 1.75rem; color: #273f33; margin: 0; }
.intro p { color: #607467; margin: .3rem 0 0; }
.card-heading { background:#e2e9df; border-radius: 14px; padding: .8rem 1rem;
  margin: .2rem 0 .8rem; min-height: 76px; }
.card-heading strong { display: block; color:#244434; font-size:1.08rem; }
.card-heading span { color:#62766a; font-size:.87rem; }
.card-photo {
    width: 100%;
    aspect-ratio: 4 / 3;
    object-fit: cover;
    border-radius: 10px;
    margin-bottom: .4rem;
}
.future-note { background:#ece9dc; border:1px solid #dad6c5; border-radius:10px;
  padding:.75rem; color:#696c5d; margin-top:.55rem; font-size:.9rem; }
.result-header { color:#274234; margin:2rem 0 .7rem; }
.result-card { background:white; border:1px solid #e1e6dc; border-radius:14px;
  padding:1rem 1.2rem; margin-bottom:.8rem; box-shadow:0 3px 12px rgba(27,42,31,.04); }
.result-card h4 { margin:0 0 .45rem; color:#233c2e; }
.result-card p { margin:.12rem 0; color:#526556; }
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primary"] {
  background:#294e3a; border-color:#294e3a; border-radius:12px; font-weight:600; }
@media(max-width:700px) { .hero { min-height:240px; } .hero-content{padding:1rem;} }
</style>
""", unsafe_allow_html=True)

st.markdown(
    f'<div class="hero" style="{hero_style}">'
    '<div class="hero-content"><h1>Swiss Hiking Matcher</h1>'
    '<p>Find your perfect hike.</p></div></div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="intro"><h2>Your next adventure starts here.</h2>'
    '<p>Set your preferences and discover hikes across Switzerland.</p></div>',
    unsafe_allow_html=True,
)

# Only the first card is connected to filtering. Other sections are clearly marked as previews.
with st.form("hiking_search"):

    hike_col, travel_col, weather_col = st.columns(3, gap="large")

    with hike_col:
        st.markdown('<div class="card-heading"><strong>🥾 Hike description</strong>'
                    '<span>Choose the kind of hike you enjoy</span></div>', unsafe_allow_html=True)
        first_image = IMAGES_DIR / "Beispielbild 1.jpeg"
        if first_image.is_file():
            img = ImageOps.fit(Image.open(first_image), (800, 600))
            st.image(img, use_container_width=True)
            
        min_distance, max_distance = st.slider(
            "Distance (km)", 0.0, float(max_distance_limit),
            (0.0, float(max_distance_limit)), step=0.5,
        )
        min_ascent, max_ascent = st.slider(
            "Ascent (m)", 0, max_ascent_limit, (0, max_ascent_limit), step=50,
        )
        min_descent, max_descent = st.slider(
            "Descent (m)", 0, max_descent_limit, (0, max_descent_limit), step=50,
        )
        min_duration_h, max_duration_h = st.slider(
            "Duration (hours)", 0.0, float(max_duration_hours),
            (0.0, float(max_duration_hours)), step=0.5,
        )
        difficulty_options = ["easy", "medium", "difficult"]
        selected_technical = st.multiselect("Technical difficulty", difficulty_options)
        st.caption("No difficulty selected = all levels accepted.")

    with travel_col:
        st.markdown('<div class="card-heading"><strong>🚗 How do I get there?</strong>'
                    '<span>Plan your journey to the trailhead</span></div>', unsafe_allow_html=True)
        second_image = IMAGES_DIR / "Beispielbild 2.jpeg"
        if second_image.is_file():
            img = ImageOps.fit(Image.open(second_image), (800, 600))
            st.image(img, use_container_width=True)
            
    #neu auto filter
        start_location = st.text_input(
        "Starting location",
        value="Winterthur",
        placeholder="e.g. Zürich"
    )

    max_driving_time = st.slider(
        "Maximum driving time (minutes)",
        min_value=15,
        max_value=120,
        value=90,
        step=15
    )

    with weather_col:
        st.markdown('<div class="card-heading"><strong>☀️ Weather</strong>'
                    '<span>Find suitable conditions for your hike</span></div>', unsafe_allow_html=True)
        third_image = IMAGES_DIR / "Beispielbild 3.jpg"
        if third_image.is_file():
            img = ImageOps.fit(Image.open(third_image), (800, 600))
            st.image(img, use_container_width=True)
            
        selected_date = st.date_input(
            "Hiking date",
            value=date.today(),
            min_value=date.today(),
            max_value=date.today() + timedelta(days=6)
        ) #neu wetter filter

        max_rain = st.slider(
            "Maximum rainfall (mm)",
            0.0, 30.0, 2.0, step=0.5
        ) #neu wetter filter

        min_temperature, max_temperature = st.slider(
            "Temperature range (°C)",
            -10, 30, (0, 10)
        ) #neu wetter filter

        # --- Personal ML Profile ---
    st.subheader("👤 Your hiking profile")
    st.caption("Help us predict how demanding each hike will feel for you.")

    fitness_level = st.select_slider(
        "Personal fitness",
        options=[1, 2, 3, 4, 5],
        value=3
    )

    fitness_descriptions = {
        1: "I rarely exercise and get tired quickly.",
        2: "I occasionally exercise but have limited endurance.",
        3: "I exercise regularly and have average endurance.",
        4: "I exercise several times a week and have good endurance.",
        5: "I train intensively and have excellent endurance."
    }

    st.caption("  \n".join(
    f"**{level}:** {description}"
    for level, description in fitness_descriptions.items()
))

    experience_level = st.select_slider(
        "Hiking experience",
        options=[1, 2, 3, 4, 5],
        value=3
    )

    experience_descriptions = {
        1: "I have little or no hiking experience.",
        2: "I occasionally go on short, easy hikes.",
        3: "I hike several times a year.",
        4: "I regularly go on longer mountain hikes.",
        5: "I am very experienced with demanding mountain hikes."
    }

    st.caption("  \n".join(
    f"**{level}:** {description}"
    for level, description in experience_descriptions.items()
))

    age = st.number_input(
        "Age",
        min_value=18,
        max_value=80,
        value=25,
        step=1
    )

    st.divider()

    st.write("")
    submitted = st.form_submit_button("Find my hikes →", type="primary", use_container_width=True)

if submitted:
    filtered_hikes = filter_hikes(
        hikes,
        min_distance=min_distance,
        max_distance=max_distance,
        min_ascent=min_ascent,
        max_ascent=max_ascent,
        min_descent=min_descent,
        max_descent=max_descent,
        min_duration=min_duration_h * 60,
        max_duration=max_duration_h * 60,
        selected_technical=selected_technical,
    )
    #neu auto filter
    if not start_location.strip():
        st.error("Please enter a starting location.")
        st.stop()

    try:
        with st.spinner("Calculating driving times..."):
            filtered_hikes = filter_hikes_by_car(
                hikes=filtered_hikes,
                start_location=start_location.strip(),
                max_driving_time=max_driving_time
            )

    except Exception as error:
        st.error(f"Car routes could not be calculated: {error}")
        st.stop()

 # 2. Zusätzlich nach Wetter filtern
    try:
        with st.spinner("Checking weather forecasts..."):

            filtered_hikes = filter_hikes_by_weather(
                hikes=filtered_hikes,
                selected_date=selected_date,
                max_rain=max_rain,
                min_temperature=min_temperature,
                max_temperature=max_temperature
            )

    except Exception as error:
        st.error(f"Weather forecast could not be loaded: {error}")
        st.stop()

    # 3. Gefilterte Wanderungen speichern
    st.session_state["matching_hikes"] = filtered_hikes
    st.session_state["fitness_level"] = fitness_level
    st.session_state["experience_level"] = experience_level
    st.session_state["age"] = age
    st.session_state["hike_page"] = 1
    st.session_state["weather_date"] = str(selected_date)


if "matching_hikes" in st.session_state:
    results = st.session_state["matching_hikes"]
    st.markdown('<h2 class="result-header">Your matching hikes</h2>', unsafe_allow_html=True)
    st.metric("Matching hikes", len(results))

    if not results:
        st.info("No hikes match your selection. Try widening the filters.")
    else:
        # Don't render hundreds of result cards at once.
        count_to_show = st.selectbox("Show first", [10, 20, 50], index=1)

        #Von Kathi Z. 211 bis 225
                # Pagination: calculate which hikes belong to the current page
        total_pages = max(1, math.ceil(len(results) / count_to_show))

        if "hike_page" not in st.session_state:
            st.session_state["hike_page"] = 1

        st.session_state["hike_page"] = min(
            st.session_state["hike_page"], total_pages
        )

        current_page = st.session_state["hike_page"]

        start_index = (current_page - 1) * count_to_show
        end_index = start_index + count_to_show



        for hike in results[start_index:end_index]:
        
            with st.container(border=True):
        
                st.subheader(str(hike.get("name") or "Unnamed hike"))
                                # Persönliche Anstrengung mit ML vorhersagen
                if all(hike.get(key) is not None for key in [
                    "distance_km", "duration_min", "ascent_m", "descent_m"
                ]):
                    personal_rating = predict_endurance(
                        distance_km=hike["distance_km"],
                        duration_min=hike["duration_min"],
                        ascent_m=hike["ascent_m"],
                        descent_m=hike["descent_m"],
                        fitness_level=st.session_state["fitness_level"],
                        experience_level=st.session_state["experience_level"],
                        age=st.session_state["age"]
                    )

                # Zwei Spalten: links Wanderung, rechts Diagramm
                left_col, right_col = st.columns([1, 1], gap="large")
        
                with left_col:
        
                    # Wanderbild
                    images = hike.get("images") or []
        
                    if images:
                        st.image(images[0], use_container_width=True)
        
                    # Wanderroute
                    itinerary = hike.get("itinerary") or []
        
                    if itinerary:
                        st.write("📍 " + " → ".join(itinerary))
        
                    # Wanderinformationen
                    metrics = st.columns(2)
        
                    metrics[0].write(f"🥾 {hike['distance_km']} km")
                    metrics[1].write(f"↗ {hike['ascent_m']} m")
        
                    metrics[0].write(f"↘ {hike['descent_m']} m")
                    metrics[1].write(
                        f"⏱ {hike['duration_min'] / 60:.1f} h"
                    )
        
                    st.write(f"Personal endurance difficulty: {personal_rating}/10")
                    st.write(f"Technical difficulty: {hike['technical_difficulty'].capitalize()}")
        
                with right_col:
        
                    st.markdown("#### 🌡️ Hourly temperature forecast")
        
                    weather = hike.get("weather") or {}
                    forecast = weather.get("hourly_temperature", [])
        
                    if forecast:
                        show_temperature_chart(forecast)
                    else:
                        st.info("No hourly temperature data available.")
                        #neu auto filter
                        if hike.get("driving_time_min") is not None:
                            st.write(f"🚗 Driving time: {hike['driving_time_min']} minutes")
                            st.write(f"Driving distance: {hike['driving_distance_km']} km")
                        
                        # Wetterprognose anzeigen
                        weather = hike.get("weather")
        
                        if weather:
                            st.markdown("#### 🌤️ Weather forecast")
        
                            col1, col2, col3 = st.columns(3)
        
                            with col1:
                                st.metric(
                                    "Minimum temperature",
                                    f"{weather['temperature_min']:.1f} °C"
                                )
        
                            with col2:
                                st.metric(
                                    "Maximum temperature",
                                    f"{weather['temperature_max']:.1f} °C"
                                )
        
                            with col3:
                                st.metric(
                                    "Rainfall",
                                    f"{weather['rain_mm']:.1f} mm"
                                )
        
                            st.caption(f"Forecast for {weather['date']}")
                        # Kathi Z. 235 - 251 Additional hiking information
                        with st.expander("More information"):
        
                            description = hike.get("description")
                            if description:
                                st.write(description)
        
                            season = hike.get("season")
                            if season:
                                st.write(f"**Season:** {season}")
        
                            schweizmobil_url = hike.get("schweizmobil_url")
                            if schweizmobil_url:
                                st.link_button(
                                    "View on SchweizMobil",
                                    schweizmobil_url
                                )
        # Von Rocio ursprünlich: 
        # if len(results) > count_to_show:
        #     st.caption(f"Showing {count_to_show} of {len(results)} matching hikes.")
        # Von Kathi neu: Z. 273-305
        # Navigation between result pages
        prev_col, page_col, next_col = st.columns([1, 2, 1])
                
        with prev_col:
            if st.button(
                "← Previous",
                disabled=current_page == 1,
                key="previous_page"
            ):
                st.session_state["hike_page"] -= 1
                st.rerun()
                
        with page_col:
            st.markdown(
                f"<p style='text-align:center;'>"
                f"Page {current_page} of {total_pages}"
                f"</p>",
                unsafe_allow_html=True
            )
                
        with next_col:
            if st.button(
                "Next →",
                disabled=current_page == total_pages,
                key="next_page"
            ):
                st.session_state["hike_page"] += 1
                st.rerun()
                
        st.caption(
            f"Showing {start_index + 1}–"
            f"{min(end_index, len(results))} "
            f"of {len(results)} matching hikes."
        )
else:
    st.info("Choose your preferences above and click ‘Find my hikes’ to see results.")
