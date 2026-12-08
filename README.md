Dear Users and Graders, we feel honored that you found the time to read this very important readme. 
This is the description of the project of Group 4.9. We focussed on creating an app called "Swiss Hiking Matcher". And because our naming wasn't very spectacular, this is excatly what the app does. It is designed to help you find the perfect hiking opportunity for you in Switzerland. 
You can find your routes (based on swissmobil(JSON)) and select your preferred hiking day(if you want to go on the weekend but it's only tuesday), filter through temperature, rain level (openmeteo (API)), length, difficulty, ascend, descend and duration (all swissmobil). Additionally you can take any city in Switzerland as your starting point and set a maximum driving time (openrouteservice (API)) to limit the radius of where you'll find your hike.
You can create your own Hiking Profile based on personal fitness level and hiking experience to get a personalized endurance difficulty for every route. This part is done by machine learning. 
When finding your hikes you get a diagram with all the routes listed by the 2 factors that best describe the entertainment level of your hike: Distance and Ascend. Afterwards you can see every single matching route with an image from the hike, the temperature diagram for that specific date, and some other data about the route.

We have some recommendations for you to enhance your experience. First of all we would advise you to use light mode in your browser, as the fonts on the website would change to white in dark mode, but the background color wouldn't change with it.
The next piece of advice is for your starting Points. As you know in Switzerland there are some places with the same name in different cantons. If you want to use any of these places please use the canton abbreviation as well, e.g. Pfäffikon ZH or Pfäffikon SZ. 

To run the app you first need to check that you have all the required libraries installed. They are all listed in the requirements.txt, so just pip install all of it. Afterwards you should be able to run it through "streamlit run (File Path)app.py".
    
The Machine Learning in our project predicts an endurance level for any given hike using a support vector regression model. Training Data limits the accuracy for routes longer than 30km and/or 12 hours.

We think it is best when you see it all on your own, so have fun :)

Jonathan, Katharina, Magnus and Rocío 
