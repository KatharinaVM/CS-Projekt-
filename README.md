This is the description of the project of Group 4.9. We will focus on creating an app for...


use in light mode in browser 
Place names double kanton 




Kathi: 
Wichtig ist die Unterscheidung:
- Beim Training: Nur Wanderungen mit maximal 30 km und 12 Stunden wurden berücksichtigt.
- In der App: Die Funktion predict_endurance() enthält selbst keine Begrenzung auf 30 km oder 12 Stunden.
Das bedeutet: Das Modell kann theoretisch auch für eine 40-km-Wanderung eine Bewertung berechnen. Diese wäre aber weniger zuverlässig, weil das Modell nicht mit solchen langen Wanderungen trainiert wurde.

Meine Empfehlung wäre deshalb, persönliche Anstrengungsbewertungen in der App nur für Wanderungen bis 30 km und 12 Stunden anzuzeigen.

Aktuell ist diese Einschränkung in der Vorhersagefunktion noch nicht eingebaut.