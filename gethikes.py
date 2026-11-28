# The following code was developed with the assistance of OpenAI's ChatGPT.

# Collect hiking routes from the MySwitzerland Open Data API and save them locally.

# Import libraries required for hiking data collection
import requests  # Send requests to the MySwitzerland API
import json      # Read and save JSON files
import os        # Access environment variables and check files
import time      # Add waiting time between API requests
from dotenv import load_dotenv  # Load variables from the .env file

# Load the API credentials from the .env file.
load_dotenv()

API_KEY = os.getenv("SWITZERLAND_API_KEY")
REQUEST_DELAY = 1.1 # Wait between API requests to reduce the risk of exceeding rate limits.

# Define the API endpoint for retrieving tour data
url = "https://opendata.myswitzerland.io/v1/tours"

# Provide the API key to authenticate our API requests
headers = {
    "x-api-key": API_KEY
}

# Filter the MySwitzerland API results to retrieve only hiking routes
params = {
    "facet.filter": [
        "origin:schweiz-mobil",
        "routestypes:hike"
    ]
}

# Send requests to the MySwitzerland API with a short delay to avoid too many requests and check for HTTP errors
def api_get(url, **kwargs):
    time.sleep(REQUEST_DELAY)
    response = requests.get(url, headers=headers, **kwargs)
    response.raise_for_status()
    return response

# Resume hiking data collection from the last saved progress or start from page 0 if no progress file exists
PROGRESS_FILE = "hiking_progress.json"

if os.path.exists(PROGRESS_FILE):
    with open(PROGRESS_FILE, "r", encoding="utf-8") as file:
        progress = json.load(file)
        page_to_load = progress.get("next_page", 0)
else:
    # Start with page 0
    page_to_load = 0

# Limit the number of API pages processed per run
PAGES_PER_RUN = 20

# Load previously collected hiking data or create an empty list. Store existing hike IDs to prevent duplicate entries.
if os.path.exists("hikes_data.json"):
    with open("hikes_data.json", "r", encoding="utf-8") as file:
        hiking_data = json.load(file)
else:
    hiking_data = []

existing_ids = {hike["id"] for hike in hiking_data}

# Retrieve hiking routes from the MySwitzerland API page by page,
# starting from the last saved progress and applying the defined filters
for page in range(page_to_load, page_to_load + PAGES_PER_RUN):

    print(f"Processing page {page}...")

    page_params = params.copy()
    page_params["page"] = page

    response = api_get(url, params=page_params)
    hikes = response.json()["data"]

# Iterate through the hikes on the current API page and skip hikes that are already stored in hikes_data.json
    for item in hikes:

        if item.get("identifier") in existing_ids:
            continue
        # Retrieve detailed information about the individual hike using its specific MySwitzerland API URL
        detail_url = item["links"]["self"]
        detail = api_get(detail_url).json()["data"]
        # Extract relevant data sections:
        specs = detail.get("specs", {}) # distance, duration, elevation and season
        mobility = detail.get("switzerlandMobility", {}) # difficulty levels, route category and geometry link
        geo = detail.get("geo", {})  # geographical location (latitude and longitude)
        
        # Extract additional hike characteristics and categories, such as landscape, route type and points of interest
        classifications = {}

        for c in detail.get("classification", []):
            if "name" in c:
                classifications[c["name"]] = [
                    v.get("name")
                    for v in c.get("values", [])
                ]

        # Extract and store image URLs for displaying hike images in the app
        images = [
            image.get("url")
            for image in detail.get("image", [])
            if image.get("url")
        ]

        # Extract the names of places along the hiking route
        itinerary = [
            place.get("name")
            for place in detail.get("itinerary", [])
            if place.get("name")
        ]

        # Retrieve the geographical coordinates of the hiking route and combine all route segments into a single list of coordinates
        geodata_url = mobility.get("geodata")
        route_points = []

        if geodata_url:
            geo_data = api_get(geodata_url).json()

            coordinates = []

            for feature in geo_data.get("features", []):
                geometry = feature.get("geometry", {})
                geometry_type = geometry.get("type")
                coords = geometry.get("coordinates", [])

                if geometry_type == "LineString":
                    coordinates.extend(coords)

                elif geometry_type == "MultiLineString":
                    for line in coords:
                        coordinates.extend(line)

            if coordinates:

                  # Select seven points along the hiking route (start, five intermediate points and end) for car accessibility calculations
                indices = [
                    round(i * (len(coordinates) - 1) / 6)
                    for i in range(7)
                ]
                # Store the selected coordinates in latitude-longitude order
                route_points = [
                    [coordinates[i][1], coordinates[i][0]]
                    for i in indices
                ]

        # Skip hikes without route coordinates, as these are required for car accessibility calculations
        if not route_points:
            continue
        # Combine all relevant hiking information into a standardized dictionary for later use in the application
        hike = {
            "id": detail.get("identifier"),
            "name": detail.get("name"),
            "description": detail.get("abstract"),

            "distance_km": specs.get("distance"),
            "duration_min": specs.get("duration"),
            "ascent_m": specs.get("ascent"),
            "descent_m": specs.get("descent"),
            "season": specs.get("season"),
            "barrier_free": specs.get("barrierFree"),

            "latitude": geo.get("latitude"),
            "longitude": geo.get("longitude"),

            "technical_difficulty":
                mobility.get("requirements", {}).get("technical"),

            "endurance_difficulty":
                mobility.get("requirements", {}).get("endurance"),

            "route_category": mobility.get("routeCategory"),
            "stage": mobility.get("stage"),

            "classifications": classifications,
            "images": images,
            "itinerary": itinerary,

            "myswitzerland_url": detail.get("url"),
            "schweizmobil_url": mobility.get("url"),
            "route_points": route_points
        }
        # Add the new hike to the dataset and register its ID to prevent duplicates
        hiking_data.append(hike)
        existing_ids.add(hike["id"])

    # Save all collected hiking data to hikes_data.json after each API page to reduce data loss if the program is interrupted
    with open("hikes_data.json", "w", encoding="utf-8") as file:
        json.dump(
            hiking_data,
            file,
            ensure_ascii=False,
            indent=2
        )

    # Update hiking_progress.json after successfully saving the hiking data so the next run can continue from the following API page
    with open(PROGRESS_FILE, "w", encoding="utf-8") as file:
        json.dump({"next_page": page + 1}, file)

    # Display the completed API page and total number of saved hikes
    print(
        f"Page {page} complete - "
        f"{len(hiking_data)} hikes saved"
    )
# Confirm that the current data collection run is complete
print("Finished.")