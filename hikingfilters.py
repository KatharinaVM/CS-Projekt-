# The following code was developed with the assistance of OpenAI's ChatGPT.

# This script filters the hiking dataset based on the user's preferences and returns only hikes that meet all selected criteria.


import json 
# Load the hiking data from hikes_data.json for the filtering process.
with open("hikes_data.json", "r", encoding="utf-8") as file:
    hikes = json.load(file) 


# Definition of filter function using the user's selected ranges for distance, ascent, descent, duration and technical difficulty.

def filter_hikes (
    hikes,
    min_distance,
    max_distance, 
    min_ascent,
    max_ascent,
    min_descent,
    max_descent,
    max_duration,
    min_duration,
    selected_technical, 
):
    result = []     # Initialize an empty list to store all matching hikes.
    # Iterate through all hikes in the dataset.
    for hike in hikes: 

        #Skip hikes with missing information
        if (
            hike.get ("distance_km") is None
            or hike.get ("ascent_m") is None
            or hike.get ("descent_m") is None
            or hike.get ("duration_min") is None
            or hike.get ("technical_difficulty") is None
        ): 
            continue

        # Check whether the hike meets all user-selected filter criteria.
        # If no technical difficulty is selected, all difficulty levels are accepted.
        if (
            min_distance <= hike ["distance_km"] <= max_distance
            and min_ascent <= hike ["ascent_m"] <= max_ascent
            and min_descent <= hike ["descent_m"] <= max_descent
            and min_duration <= hike ["duration_min"] <= max_duration
            and (
                    not selected_technical
                    or hike["technical_difficulty"] in selected_technical
                )

        ): 
            result.append (hike) # Add matching hikes to the result list.
    return result  # Return all hikes that meet the selected criteria.

# Test the filter function using predefined filter ranges and all available technical difficulty levels.
filtered_hikes = filter_hikes(
    hikes,
    min_distance=0,
    max_distance=100,
    min_ascent=0,
    max_ascent=4100,
    min_descent=0,
    max_descent=2800,
    min_duration=0,
    max_duration=1440,
    selected_technical=["medium","easy","difficult"],
)



# Print the main characteristics of each matching hike to inspect the filtering results.
for hike in filtered_hikes:
    print(f"Name: {hike['name']}")
    print(f"Distance: {hike['distance_km']} km")
    print(f"Ascent: {hike['ascent_m']} m")
    print(f"Descent: {hike['descent_m']} m")
    print(f"Duration: {hike['duration_min']} min")
    print(f"Technical difficulty: {hike['technical_difficulty']}")
    print("-" * 40)



