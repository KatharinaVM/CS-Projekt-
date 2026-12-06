# This code was developed and refined with the assistance of ChatGPT Codex.
# External references are provided in the relevant sections.
# Basic programming concepts are based on the course lecture material.

import os
import json
import math
import openrouteservice
from dotenv import load_dotenv
import requests
import streamlit as st

# Load the API key from the environment file
load_dotenv(".env")
load_dotenv(".env.jonathan")

# Retrieve the API key without storing it directly in the code
api_key = os.getenv("ORS_API_KEY")

# Set up the OpenRouteService client with our API key
# Reference: https://openrouteservice-py.readthedocs.io/en/latest/
client = openrouteservice.Client(
    key=api_key,
    base_url="https://api.heigit.org/openrouteservice"
)

# Calculate the driving distance and time between two locations
# Reference: https://openrouteservice-py.readthedocs.io/en/latest/openrouteservice.html
def get_car_route(start_coordinates, destination_coordinates):

    coordinates = [
        start_coordinates,
        destination_coordinates
    ]

    # Request the driving route between the two locations
    route = client.directions(
        coordinates=coordinates,
        profile="driving-car",
        format="geojson"
    )

    # Extract the driving distance and duration from the API response
    distance = route["features"][0]["properties"]["segments"][0]["distance"]
    duration = route["features"][0]["properties"]["segments"][0]["duration"]

    # Convert metres to kilometres and seconds to minutes
    distance_km = distance / 1000
    duration_minutes = duration / 60

    return distance_km, duration_minutes

# function to get the coordinates from our input location
def get_coordinates(place):

    url = "https://api.heigit.org/pelias/v1/search"

    # Restrict the location search to towns and cities in Switzerland
    parameters = {
        "text": place,
        "boundary.country": "CHE",
        "layers": "locality",
        "api_key": api_key
    }

    # Send the API request with a timeout of 15 seconds
    response = requests.get(
        url,
        params=parameters,
        timeout=15
    )

    # Check whether the API request was successful
    response.raise_for_status()

    result = response.json()

    # Raise an error if the entered location could not be found
    if not result.get("features"):
        raise ValueError(
            "No coordinates found for: " + place
        )

    # Extract the longitude and latitude of the first search result
    coordinates = result["features"][0]["geometry"]["coordinates"]

    return coordinates

# function checks the driving time from desired location
def check_driving_time(driving_time, max_driving_time):

    if driving_time <= max_driving_time:
        return True
    else:
        return False

# Calculate the straight-line distance between two locations
# using the Haversine formula.
# Reference for the mathematical implementation:
# https://stackoverflow.com/questions/27928
def get_straight_line_distance(start_coordinates, destination_coordinates):

    start_longitude, start_latitude = start_coordinates
    destination_longitude, destination_latitude = destination_coordinates

# Convert latitude and longitude from degrees to radians
    latitude_1 = math.radians(start_latitude)
    latitude_2 = math.radians(destination_latitude)

    latitude_difference = math.radians(
        destination_latitude - start_latitude
    )

    longitude_difference = math.radians(
        destination_longitude - start_longitude
    )

# Apply the Haversine formula
    a = (
        math.sin(latitude_difference / 2) ** 2
        + math.cos(latitude_1)
        * math.cos(latitude_2)
        * math.sin(longitude_difference / 2) ** 2
    )

# Calculate the angular distance between the two points
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

# Average radius of the Earth in kilometres
    earth_radius_km = 6371

    return earth_radius_km * c


# Cache the results for one hour to avoid repeated API requests
# Reference: https://docs.streamlit.io/develop/concepts/architecture/caching
@st.cache_data(ttl=3600, show_spinner=False)
def filter_hikes_by_car(hikes, start_location, max_driving_time):

    # Convert the user's starting location into coordinates
    start_coordinates = get_coordinates(start_location)

    # First filter hikes by straight-line distance
    nearby_hikes = []

    # Estimate the maximum reachable distance assuming a speed of 130 km/h
    # This reduces the number of necessary API requests
    max_straight_line_distance = (max_driving_time / 60) * 130

    for hike in hikes:

        # Skip hikes with missing coordinates
        if hike["longitude"] is None or hike["latitude"] is None:
            continue

        hike_coordinates = [
            hike["longitude"],
            hike["latitude"]
        ]

        straight_line_distance = get_straight_line_distance(
            start_coordinates,
            hike_coordinates
        )

        # Only keep hikes within the estimated reachable distance
        if straight_line_distance <= max_straight_line_distance:
            nearby_hikes.append(hike)
    
    # Process hikes in groups of five to keep API requests small
    batch_size = 5

    reachable_hikes = []

    # Function to calculate the driving times for a group of hikes
    def process_batch(batch):
        print("Processing a batch of", len(batch), "hikes")

        # Store the starting location first, followed by the hiking destinations
        locations = [start_coordinates]

        for hike in batch:
            locations.append([
                hike["longitude"],
                hike["latitude"]
            ])

        # Calculate driving times and distances for several hikes
        # in one API request instead of requesting each hike separately.
        # Reference: https://github.com/GIScience/openrouteservice-py/blob/master/openrouteservice/distance_matrix.py
        try:
            matrix = client.distance_matrix(
                locations=locations,
                profile="driving-car",
                sources=[0],
                destinations=list(range(1, len(locations))),
                metrics=["distance", "duration"]
            )

        # Handle errors returned by the OpenRouteService API  
        except openrouteservice.exceptions.ApiError as error:

            print("Original ORS error:", error)

            # Stop the calculation if access to the API is denied
            if error.status == 403:
                raise RuntimeError(
                    "OpenRouteService returned HTTP 403. "
                    "Cannot calculate complete hiking results."
                ) from error

            print("Matrix API error:", error)

            # Stop if the request still fails for a single hike
            if len(batch) == 1:
                raise RuntimeError(
                    "Could not calculate the driving time for: "
                    + batch[0]["name"]
                ) from error

            # Split the failed batch into two smaller groups
            midpoint = len(batch) // 2

            # Recursively retry the API request for both smaller groups
            process_batch(batch[:midpoint])
            process_batch(batch[midpoint:])

            return

        # Handle network connection errors and timeouts
        except (requests.exceptions.RequestException, TimeoutError) as error:
            raise RuntimeError(
                "Network error while calculating driving times. "
                "The hiking results could not be completed."
            ) from error

        # Use enumerate to match each hike with its corresponding API result
        # Reference: https://stackoverflow.com/questions/522563
        for i, hike in enumerate(batch):

            duration_seconds = matrix["durations"][0][i]
            distance_meters = matrix["distances"][0][i]

            # Skip hikes for which no driving route was returned
            if duration_seconds is None or distance_meters is None:
                continue

            # Convert the API results into minutes and kilometres
            duration_minutes = duration_seconds / 60
            distance_km = distance_meters / 1000

            # Check if the hike is within the user's maximum driving time
            if check_driving_time(duration_minutes, max_driving_time):

                # Create a copy so that the original hiking data remains unchanged
                # Reference: https://stackoverflow.com/questions/2465921
                reachable_hike = hike.copy()

                # Add the rounded driving time and distance to the hike
                reachable_hike["driving_time_min"] = round(duration_minutes)
                reachable_hike["driving_distance_km"] = round(distance_km, 1)

                reachable_hikes.append(reachable_hike)

    # Loop through all nearby hikes in batches of five
    # Split the list of nearby hikes into batches of five
    # Reference for list batching:
    # https://stackoverflow.com/a/312472
    for start_index in range(0, len(nearby_hikes), batch_size):

        batch_number = start_index // batch_size + 1
        print("Processing batch:", batch_number)

        batch = nearby_hikes[start_index:start_index + batch_size]

        process_batch(batch)

    return reachable_hikes

# Test our reusable function
if __name__ == "__main__":

    # Load hiking data
    with open("hikes_data.json", "r", encoding="utf-8") as file:
        hikes = json.load(file)

    # Run the car accessibility filter
    reachable_hikes = filter_hikes_by_car(
        hikes,
        start_location="Winterthur",
        max_driving_time=90
    )

    print("Reachable hikes:", len(reachable_hikes))

    for hike in reachable_hikes:
        print(
            hike["name"],
            "-",
            hike["driving_time_min"],
            "minutes"
        )