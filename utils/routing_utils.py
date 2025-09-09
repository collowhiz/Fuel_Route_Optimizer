# fuel_planner/utils/routing_utils.py
import requests
import math
import pandas as pd
import folium
from geopy.distance import geodesic
import string 
from utils.fuel_utils import *
import os
from dotenv import load_dotenv

load_dotenv()

MAPBOX_TOKEN = os.getenv("MAPBOX_TOKEN")



def geocode_location(place_name):
    """Geocode a place name to [lon, lat] using Nominatim."""
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        'q': place_name,
        'format': 'json',
        'limit': 1
    }
    headers = {
        "User-Agent": "FuelPlanner/1.0"
    }

    response = requests.get(url, params=params, headers=headers)
    response.raise_for_status()
    data = response.json()

    if not data:
        raise ValueError(f"Could not geocode location: {place_name}")

    return [float(data[0]['lon']), float(data[0]['lat'])]  # return [lon, lat]



# --- Distance Calculation ---


from math import radians, cos, sin, asin, sqrt

def haversine(coord1, coord2):
    """Calculate the distance between two (lon, lat) coordinates in miles."""
    lon1, lat1 = coord1
    lon2, lat2 = coord2
    R = 3958.8  # Earth radius in miles

    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    a = math.sin(dphi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda/2)**2
    return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))




# --- Stop Points Every 500 miles ---


def get_fuel_stops_along_route(route_coords, total_distance, interval=500):
    """Return route points where fuel stops should be placed (every `interval` miles)."""
    stop_points = []
    distance_accum = 0

    # Enforce maximum interval of 500 miles
    interval = min(interval, 500)


    for i in range(1, len(route_coords)):
        dist = haversine(route_coords[i - 1], route_coords[i])
        distance_accum += dist
        if distance_accum >= interval:
            stop_points.append(route_coords[i])
            distance_accum = 0

    return stop_points


# --- Find Cheapest Station Near Point ---

def get_cheapest_station_near(coord, fuel_df, max_radius=20):
    """Find cheapest gas station within `max_radius` miles of a coordinate."""
    min_price = float('inf')
    best_station = None
    found_any = False

    print(f"\nSearching for stations near stop point: {coord}")

    for _, row in fuel_df.iterrows():
        station_coord = [row['Longitude'], row['Latitude']]
        distance = haversine(coord, station_coord)

        if distance <= max_radius:
            print(f"  Station found at {station_coord} — {distance:.2f} miles — ${row['Retail Price']}")
            found_any = True

            if row['Retail Price'] < min_price:
                min_price = row['Retail Price']
                best_station = row

    if not found_any:
        print(f"  ⚠️ No station found within {max_radius} miles of {coord}")

    return best_station



# --- Total Fuel Cost Calculation ---

def calculate_total_fuel_cost(total_distance, fuel_stops, mpg=10):
    gallons_needed = total_distance / mpg
    avg_price = sum([s['Retail Price'] for s in fuel_stops]) / len(fuel_stops) if fuel_stops else 0
    return round(gallons_needed * avg_price, 2)




# --- Map Generation ---

def generate_route_map(route_coords, fuel_stops=None):
    if not route_coords:
        return ""

    route_map = folium.Map(location=[route_coords[0][1], route_coords[0][0]], zoom_start=6)

    # Draw route polyline
    folium.PolyLine([(lat, lon) for lon, lat in route_coords],
                    color='blue', weight=4, opacity=0.8).add_to(route_map)

    # Fuel stops (if available)
    if fuel_stops:
        for stop in fuel_stops:
            folium.Marker(
                location=[stop['Latitude'], stop['Longitude']],
                popup=f"{stop['Truckstop Name']} (${stop['Retail Price']}/gal)",
                icon=folium.Icon(color='green', icon='gas-pump', prefix='fa')
            ).add_to(route_map)

    return route_map._repr_html_()

# ------process the route and cost------


def process_route_and_fuel(origin, destination, fuel_df, mpg=10, interval=500):
    origin_coords = geocode_location(origin)
    dest_coords = geocode_location(destination)

    print(f"Origin coords: {origin_coords}, Destination coords: {dest_coords}")

    route_coords, total_distance = get_route_from_mapbox(origin_coords, dest_coords)
    print(f"Total route distance: {total_distance:.2f} miles")

    stop_points = get_fuel_stops_along_route(route_coords, total_distance, interval=interval)
    print(f"Stop points generated: {len(stop_points)}")

    fuel_stops = []
    for coord in stop_points:
        station = get_cheapest_station_near(coord, fuel_df)
        if station is not None:
            fuel_stops.append(station)
        else:
            print(f"No station found within radius at {coord}")

    print(f"Fuel stops found: {len(fuel_stops)}")

    total_cost = calculate_total_fuel_cost(total_distance, fuel_stops, mpg=mpg)
    print(f"Estimated fuel cost: ${total_cost}")

    route_map_html = generate_route_map(route_coords, fuel_stops)
    return route_map_html, round(total_cost, 2)



# ----get the route from mapbox
import requests

def get_route_from_mapbox(start_coords, end_coords, access_token=MAPBOX_TOKEN):
   coordinates = f"{start_coords[0]},{start_coords[1]};{end_coords[0]},{end_coords[1]}"
   url = f'https://api.mapbox.com/directions/v5/mapbox/driving/{coordinates}'

   params = {
    'access_token': access_token,
    'geometries': 'geojson',
    'overview': 'full'
    }

   response = requests.get(url, params=params)
   data = response.json()

   if 'routes' in data and data['routes']:
        route = data['routes'][0]
        coords = route['geometry']['coordinates']  # This is a list of [lon, lat]
        distance_miles = route['distance'] * 0.000621371  # meters to miles
        return coords, distance_miles
   else:
        raise Exception("No route found from Mapbox.")
    


