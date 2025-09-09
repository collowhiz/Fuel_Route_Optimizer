# fuel_planner/utils/fuel_utils.py

import pandas as pd
from geopy.distance import geodesic
from utils.fuel_loader import load_fuel_data
import requests
import os
from dotenv import load_dotenv

load_dotenv()

MAPBOX_TOKEN = os.getenv("MAPBOX_TOKEN")


# Load once globally (optional optimization)
fuel_df = load_fuel_data()


def get_route(start_coords, end_coords, token):
    """Fetch route from Mapbox between start and end coordinates."""
    coordinates = f"{start_coords[0]},{start_coords[1]};{end_coords[0]},{end_coords[1]}"
    url = f"https://api.mapbox.com/directions/v5/mapbox/driving/{coordinates}"
    
    params = {
        'access_token': MAPBOX_TOKEN,
        'geometries': 'geojson',
        'overview': 'full'
    }

    response = requests.get(url, params=params)
    data = response.json()

    if data['code'] != 'Ok':
        raise Exception(f"Mapbox API error: {data.get('message', 'Unknown error')}")

    geometry = data['routes'][0]['geometry']['coordinates']  # [[lon, lat], ...]
    distance_km = round(data['routes'][0]['distance'] / 1000, 2)

    return {
        'distance_km': distance_km,
        'route_geometry': geometry  # Keep as [lon, lat] for folium compatibility
    }

