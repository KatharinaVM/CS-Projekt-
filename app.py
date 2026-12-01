# Parts of this code were developed and refined with the assistance of ChatGPT.
# External references are provided in the relevant sections.
# Additional references were consulted retrospectively to explain the techniques used.

# import libraries for the user interface, data processing, file handling and image formatting
import streamlit as st
import base64
import json
import math
from pathlib import Path
from datetime import date, timedelta 
from weather_filter import show_temperature_chart
from PIL import Image, ImageOps
import os
import pandas as pd 
import altair as alt


# import functions for hiking filter, weather filtering, driving routes and personal endurance prediction
from hikingfilters import filter_hikes
from weather_filter import filter_hikes_by_weather 
from car_routes import filter_hikes_by_car 
from predict_endurance import predict_endurance # import the function for predicting the individual endurance difficulty of a hike

# define the project directory and the directory containing the images
# related reference: https://stackoverflow.com/questions/5137497/find-the-current-directory-and-files-directory/32711758
BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "images"

# configure the page title, icon, layout and initial sidebar state
st.set_page_config(
    page_title="Swiss Hiking Matcher",
    page_icon="🥾",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# convert a local image into a Base64 data URI so that it can be embedded directly as a CSS background without external hosting
# related reference: https://stackoverflow.com/questions/24219446/render-image-without-saving/24219967
def image_data_uri(path: Path) -> str:
    """Encode a local image for a CSS background (no external hosting needed)."""
    mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"

# load hiking data from the JSON file and cache the result to avoid reading the file again on every Streamlit run
# related reference: https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_data
@st.cache_data
def load_hikes():
    with (BASE_DIR / "hikes_data.json").open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError("hikes_data.json must contain a list of hikes.")
    return data

# handle missing or invalid JSON files and stop the app if  hiking data cannot be loaded
try:
    hikes = load_hikes()
except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
    st.error(f"Could not load hikes_data.json: {exc}")
    st.stop()

# define the required attributes for each hike
required_fields = (
    "distance_km", "ascent_m", "descent_m", "duration_min",
    "technical_difficulty"
)

# keep only hikes with complete data to calculate reliable filter limits
valid_hikes = [
    hike for hike in hikes
    if isinstance(hike, dict)
    and all(hike.get(field) is not None for field in required_fields)
]

# Calculate the maximum value of a hiking attribute and round it up to the next defined step
# Use a fallback value if no valid data is available.
def maximum_for(field: str, step: int, fallback: int) -> int:
    values = [h[field] for h in valid_hikes if isinstance(h[field], (int, float))]
    if not values:
        return fallback
    return max(step, int(math.ceil(max(values) / step) * step))

# set the upper limits of the sliders based on the available hiking data
max_distance_limit = maximum_for("distance_km", 10, 100)
max_ascent_limit = maximum_for("ascent_m", 100, 4000)
max_descent_limit = maximum_for("descent_m", 100, 4000)
max_duration_hours = max(1, int(math.ceil(maximum_for("duration_min", 60, 720) / 60)))

# use the local panorama image as the header background
# apply a dark gradient to improve text readability
# use a coloured gradient as a fallback if the image is missing
hero_path = IMAGES_DIR / "Panoramabild_Header.jpeg"
hero_style = (
    f"background-image: linear-gradient(90deg, rgba(19,38,31,.75), rgba(19,38,31,.18)), "
    f"url('{image_data_uri(hero_path)}');"
    if hero_path.is_file()
    else "background:linear-gradient(120deg,#213d32,#71836d);"
)

# customise visual appearance with colours, spacing, typography, cards and buttons
# related reference: https://stackoverflow.com/questions/69115106/how-to-remove-extra-spacing-before-the-title-in-streamlit/77221981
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

# display the panorama header with the title and subtitle
st.markdown(
    f'<div class="hero" style="{hero_style}">'
    '<div class="hero-content"><h1>Swiss Hiking Matcher</h1>'
    '<p>Find your perfect hike.</p></div></div>',
    unsafe_allow_html=True,
)

#explanation of purpose of the app to the user
st.markdown(
    '<div class="intro"><h2>Your next adventure starts here.</h2>'
    '<p>Set your preferences and discover hikes across Switzerland.</p></div>',
    unsafe_allow_html=True,
)

# group all user inputs into a single form so that filtering starts only when the user submits the form
# related reference: https://docs.streamlit.io/develop/concepts/architecture/forms
with st.form("hiking_search"):

    # division into the three sections hiking preferences, transportation and weather conditions
    hike_col, travel_col, weather_col = st.columns(3, gap="large")

    #hiking preferences 
    with hike_col:
        st.markdown('<div class="card-heading"><strong>🥾 Hike description</strong>'
                    '<span>Choose the kind of hike you enjoy</span></div>', unsafe_allow_html=True)
        
        # resize and crop the image to a consistent 4:3 aspect ratio without distorting the original proportions.
        # related reference: https://stackoverflow.com/questions/2232742/does-python-pil-resize-maintain-the-aspect-ratio/70819080
        first_image = IMAGES_DIR / "Beispielbild 1.jpeg"
        if first_image.is_file():
            img = ImageOps.fit(Image.open(first_image), (800, 600))
            st.image(img, use_container_width=True)
            
        # selection user minimum and maximum hiking distance
        # related reference: https://docs.streamlit.io/develop/api-reference/widgets/st.slider
        min_distance, max_distance = st.slider(
            "Distance (km)", 0.0, float(max_distance_limit),
            (0.0, float(max_distance_limit)), step=0.5,
        )

        # definition preferred range elevation gain 
        min_ascent, max_ascent = st.slider(
            "Ascent (m)", 0, max_ascent_limit, (0, max_ascent_limit), step=50,
        )

        # definition preferred range of elevation loss
        min_descent, max_descent = st.slider(
            "Descent (m)", 0, max_descent_limit, (0, max_descent_limit), step=50,
        )

        # selection duration hiking hours 
        min_duration_h, max_duration_h = st.slider(
            "Duration (hours)", 0.0, float(max_duration_hours),
            (0.0, float(max_duration_hours)), step=0.5,
        )

        #selection technical difficulty levels 
        difficulty_options = ["easy", "medium", "difficult"]
        selected_technical = st.multiselect("Technical difficulty", difficulty_options)
        st.caption("No difficulty selected = all levels accepted.")

    # transportation 
    with travel_col:
        st.markdown('<div class="card-heading"><strong>🚗 How do I get there?</strong>'
                    '<span>Plan your journey to the trailhead</span></div>', unsafe_allow_html=True)
        
        #same image dimensions like in the hiking session 
        second_image = IMAGES_DIR / "Beispielbild 2.jpeg"
        if second_image.is_file():
            img = ImageOps.fit(Image.open(second_image), (800, 600))
            st.image(img, use_container_width=True)
            
        # Ask the user for the starting location of their car journey.
        start_location = st.text_input(
            "Starting location",
            value="Winterthur",
            placeholder="e.g. Zürich"
        )

        # Allow the user to select the maximum acceptable driving time.
        max_driving_time = st.slider(
            "Maximum driving time (minutes)",
            min_value=15,
            max_value=120,
            value=60,
            step=15
        )

    # weather  
    with weather_col:
        st.markdown('<div class="card-heading"><strong>☀️ Weather</strong>'
                    '<span>Find suitable conditions for your hike</span></div>', unsafe_allow_html=True)
        
        #same image dimensions like in the hiking session 
        third_image = IMAGES_DIR / "Beispielbild 3.jpg"
        if third_image.is_file():
            img = ImageOps.fit(Image.open(third_image), (800, 600))
            st.image(img, use_container_width=True)
            
    # selection hiking date within the next seven days  
        selected_date = st.date_input(
            "Hiking date",
            value=date.today(),
            min_value=date.today(),
            max_value=date.today() + timedelta(days=6)
        ) 

    # definition maximum acceptable rainfall in millimetres
        max_rain = st.slider(
            "Maximum rainfall (mm)",
            0.0, 30.0, 2.0, step=0.5
        ) 

    # definition preferred outdoor temperature range 
        min_temperature, max_temperature = st.slider(
            "Temperature range (°C)",
            -20, 30, (0, 10)
        ) 

    # personal hiking profile 
    # collect personal information for the machine learning model that predicts individual difficulty of a hike 

    # user's personal fitness level on a scale from 1-5 
    st.subheader("👤 Your hiking profile")
    st.caption("Help us predict how demanding each hike will feel for you.")

    fitness_level = st.select_slider(
        "Personal fitness",
        options=[1, 2, 3, 4, 5],
        value=3
    )

    # descriptions for each fitness level in order to help user's to assess their own physical condition 
    fitness_descriptions = {
        1: "I rarely exercise and get tired quickly.",
        2: "I occasionally exercise but have limited endurance.",
        3: "I exercise regularly and have average endurance.",
        4: "I exercise several times a week and have good endurance.",
        5: "I train intensively and have excellent endurance."
    }

    # convert the dictionary into a formatted description 
    st.caption("  \n".join(
    f"**{level}:** {description}"
    for level, description in fitness_descriptions.items()
))

    # user's personal hiking experience on a scale from 1-5 
    experience_level = st.select_slider(
        "Hiking experience",
        options=[1, 2, 3, 4, 5],
        value=3
    )

    # descriptions for each hiking experience level in order to help user's to assess their own hiking experience
    experience_descriptions = {
        1: "I have little or no hiking experience.",
        2: "I occasionally go on short, easy hikes.",
        3: "I hike several times a year.",
        4: "I regularly go on longer mountain hikes.",
        5: "I am very experienced with demanding mountain hikes."
    }

    # display experience descriptions below the slider 
    st.caption("  \n".join(
    f"**{level}:** {description}"
    for level, description in experience_descriptions.items()
))

    # collection of the user's age as an input for the prediction model 
    age = st.number_input(
        "Age",
        min_value=18,
        max_value=80,
        value=25,
        step=1
    )

    # visual separation of the input fields from the submit button 
    st.divider()

    st.write("")

    # submit all selected preferences and trigger the filtering process 
    submitted = st.form_submit_button("Find my hikes →", type="primary", use_container_width=True)

# start filtering process after the form has been submitted 
if submitted:
# filter the hiking dataset according to the selected preferences and convert hiking duration from hours to minutes to match the dataset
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
    # validation of starting location before calculating driving routes 
    if not start_location.strip():
        st.error("Please enter a starting location.")
        st.stop()
        
    # further filter the remaining hikes based on driving time from the user's starting location to the trailhead 
    try:
        with st.spinner("Calculating driving times..."):
            filtered_hikes = filter_hikes_by_car(
                hikes=filtered_hikes,
                start_location=start_location.strip(),
                max_driving_time=max_driving_time
            )

    # display error message if the calculation fails 
    except Exception as error:
        st.error(f"Car routes could not be calculated: {error}")
        st.stop()

 # filter the remaining hikes using weather forecast for the selected date and user's weather preference 
    try:
        with st.spinner("Checking weather forecasts..."):

            filtered_hikes = filter_hikes_by_weather(
                hikes=filtered_hikes,
                selected_date=selected_date,
                max_rain=max_rain,
                min_temperature=min_temperature,
                max_temperature=max_temperature
            )

    # handle errors while retrieving or processing weather data 
    except Exception as error:
        st.error(f"Weather forecast could not be loaded: {error}")
        st.stop()

    # store the filtered hikes and the user's personal profile in the session state to keep the input features available for ML predictions across Streamlit reruns
    # related reference: https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state
    st.session_state["matching_hikes"] = filtered_hikes
    st.session_state["fitness_level"] = fitness_level
    st.session_state["experience_level"] = experience_level
    st.session_state["age"] = age

    # reset pagination when a new search is submitted
    st.session_state["hike_page"] = 1

    # store the selected date for the weather forecast 
    st.session_state["weather_date"] = str(selected_date)

# display results if a search has already been performed 
if "matching_hikes" in st.session_state:
    results = st.session_state["matching_hikes"]

    # display results heading and number of matching hikes 
    st.markdown('<h2 class="result-header">Your matching hikes</h2>', unsafe_allow_html=True)
    st.metric("Matching hikes", len(results))

# inform the user if no hikes match selected preferences  
    if not results:
        st.info("No hikes match your selection. Try widening the filters.")
    else:
        chart_data = pd.DataFrame([ #Visualization
            {
                "route": hike.get("name") or "Unnamed hike",
                "distance_km": hike["distance_km"],
                "ascent_m": hike["ascent_m"],
            }
            for hike in results
        ])

        x_min = max(0, float(chart_data["distance_km"].min()) - 0.5) #fixating the scale beginning, so it doesn't start at 0, for readibility
        max_result_distance = float(chart_data["distance_km"].max())# same for max
        distance_limit = st.session_state.get("chart_max_distance", max_distance)
        x_max = max(distance_limit, max_result_distance) + 0.5

        max_ascent = float(chart_data["ascent_m"].max())
        y_max = max_ascent + max(25, max_ascent * 0.08) #also fixate the y scale 

        chart = (
            alt.Chart(chart_data)
            .mark_circle(
                size=90,
                color="#28705A",
                opacity=0.85,
                stroke="white",
                strokeWidth=1, # dots of the points in the diagram
            ) #visual improvements by ChatGPT so the diagram looks nicer
            .encode(
                x=alt.X(
                    "distance_km:Q",
                    title="Distance (km)",
                    scale=alt.Scale(domain=[x_min, x_max], nice=False),
                    axis=alt.Axis(tickCount=5, grid=False),
                ),#x axis visuals 
                y=alt.Y(
                    "ascent_m:Q",
                    title="Ascent (m)",
                    scale=alt.Scale(domain=[0, y_max], nice=False),
                    axis=alt.Axis(tickCount=5, gridColor="#405249"),
                ),#y axis visuals 
                tooltip=[
                    alt.Tooltip("route:N", title="Route"),
                    alt.Tooltip("distance_km:Q", title="Distance (km)"),
                    alt.Tooltip("ascent_m:Q", title="Ascent (m)"),
                ], #what every single dot will show when you hover over them
            )
            .properties(height=320, background="#F4F2EC", padding={"top": 16, "right": 16, "bottom": 16, "left": 16})
            .configure_view(stroke=None)
            .configure_axis(
                domain=False,
                labelColor="#405249",
                titleColor="#24372E",
                labelPadding=8,
                titlePadding=12,
            ) #final diagram optic changes
        )

        st.altair_chart(chart, use_container_width=True, theme=None)
        # Allow the user to select the number of results displayed per page. 
        count_to_show = st.selectbox("Show first", [10, 20, 50], index=1)

        # Pagination 
        # calculate total number based on the result count and selected numbers per page 
        # related reference: https://stackoverflow.com/questions/72577248/is-there-a-way-to-improve-the-load-of-nosql-db-from-streamlit-app
        total_pages = max(1, math.ceil(len(results) / count_to_show))

        # initialise the current page if it does not exist yet 
        if "hike_page" not in st.session_state:
            st.session_state["hike_page"] = 1
            
       # ensure current page does not exceed total page count 
        st.session_state["hike_page"] = min(
            st.session_state["hike_page"], total_pages
        )

        current_page = st.session_state["hike_page"]

        # calculate start and end indices for the current page 
        start_index = (current_page - 1) * count_to_show
        end_index = start_index + count_to_show

        # use list slicing in order to display only the hikes on the current page 
        # related reference: https://stackoverflow.com/questions/509211/how-slicing-in-python-works

        for hike in results[start_index:end_index]:

            # display each hike in a separate container with a border 
            with st.container(border=True):

                # display the hike name or a fallback title
                st.subheader(str(hike.get("name") or "Unnamed hike"))
                
                # use the trained ML model to predict the personal endurance difficulty
                # based on the hike characteristics and the user's personal profile
                # only make a prediction if all required hiking data is available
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

                # divide the result in container into two columns: hiking information on the left and weather information on the right 
                left_col, right_col = st.columns([1, 1], gap="large")
        
                with left_col:
        
                    # display first available image of the hike 
                    images = hike.get("images") or []
        
                    if images:
                        st.image(images[0], use_container_width=True)
        
                    # display hiking itinerary and connect individual locations using arrows 
                    itinerary = hike.get("itinerary") or []
        
                    if itinerary:
                        st.write("📍 " + " → ".join(itinerary))
        
                    # arrange main hiking characteristics in two columns 
                    metrics = st.columns(2)
                    
                    # display hiking distance and elevation gain 
                    metrics[0].write(f"🥾 {hike['distance_km']} km")
                    metrics[1].write(f"↗ {hike['ascent_m']} m")

                    # display elevation loss and duration and convert the duration from minutes to hours 
                    metrics[0].write(f"↘ {hike['descent_m']} m")
                    metrics[1].write(
                        f"⏱ {hike['duration_min'] / 60:.1f} h"
                    )
                    
                    # display the predicted personal endurance difficulty on a scale from 1 to 10 alongside the original technical difficulty of the hike
                    st.write(f"Personal endurance difficulty: {personal_rating}/10")
                    st.write(f"Technical difficulty: {hike['technical_difficulty'].capitalize()}")
        
                with right_col:

                    # Display the hourly temperature forecast.
                    st.markdown("#### 🌡️ Hourly temperature forecast")

                    # Retrieve hourly temperature data from the weather dictionary.
                    weather = hike.get("weather") or {}
                    forecast = weather.get("hourly_temperature", [])

                    # Generate a temperature chart if forecast data is available.
                    if forecast:
                        show_temperature_chart(forecast)
                    else:
                        st.info("No hourly temperature data available.")

                    # Display the calculated driving time and distance if route information is available.
                    if hike.get("driving_time_min") is not None:
                        st.write(f"🚗 Driving time: {hike['driving_time_min']} minutes")
                        st.write(f"Driving distance: {hike['driving_distance_km']} km")

                    # Retrieve the daily weather forecast for the hike.
                    weather = hike.get("weather")

                    if weather:
                        st.markdown("#### 🌤️ Weather forecast")

                        # Arrange weather indicators in three columns.
                        col1, col2, col3 = st.columns(3)

                        # Display the predicted minimum temperature.
                        with col1:
                            st.metric(
                                "Minimum temperature",
                                f"{weather['temperature_min']:.1f} °C"
                            )

                        # Display the predicted maximum temperature.
                        with col2:
                            st.metric(
                                "Maximum temperature",
                                f"{weather['temperature_max']:.1f} °C"
                            )

                        # Display the predicted daily rainfall.
                        with col3:
                            st.metric(
                                "Rainfall",
                                f"{weather['rain_mm']:.1f} mm"
                            )

                        # Display the forecast date.
                        st.caption(f"Forecast for {weather['date']}")

                    # Display additional hiking information in an expandable section.
                    with st.expander("More information"):

                        # Display the hiking description if available.
                        description = hike.get("description")
                        if description:
                            st.write(description)

                        # Display the recommended hiking season.
                        season = hike.get("season")
                        if season:
                            st.write(f"**Season:** {season}")

                        # Provide a link to the original hike on SchweizMobil.
                        schweizmobil_url = hike.get("schweizmobil_url")
                        if schweizmobil_url:
                            st.link_button(
                                "View on SchweizMobil",
                                schweizmobil_url
                            )               

        # Pagination controls
        # create three columns for the previous button, the current page indicator and the next button 
        # related reference: https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state
        # related reference: https://docs.streamlit.io/develop/api-reference/execution-flow/st.rerun
        prev_col, page_col, next_col = st.columns([1, 2, 1])

        # navigate to the previous results page
        # disable button when the user is on the first page 
        with prev_col:
            if st.button(
                "← Previous",
                disabled=current_page == 1,
                key="previous_page"
            ):
                st.session_state["hike_page"] -= 1
                st.rerun()
                
        # display the current page number and the total number of pages
        with page_col:
            st.markdown(
                f"<p style='text-align:center;'>"
                f"Page {current_page} of {total_pages}"
                f"</p>",
                unsafe_allow_html=True
            )
        
        # navigate to the next results page and disable the button when the user reaches the last page         
        with next_col:
            if st.button(
                "Next →",
                disabled=current_page == total_pages,
                key="next_page"
            ):
                st.session_state["hike_page"] += 1
                st.rerun()
        # display the range of currently visible results and the total number of matching hikes      
        st.caption(
            f"Showing {start_index + 1}–"
            f"{min(end_index, len(results))} "
            f"of {len(results)} matching hikes."
        )

# display instructions if the user has not submitted a search yet 
else:
    st.info("Choose your preferences above and click ‘Find my hikes’ to see results.")
