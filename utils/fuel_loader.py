# route_api/utils/fuel_loader.py
import pandas as pd
import os

FUEL_DATA_PATH = os.path.join(os.path.dirname(__file__), '../fuel_data/fuel_data.csv')

def load_fuel_data():
    df = pd.read_csv(FUEL_DATA_PATH)
    print(df.columns)
    return df
