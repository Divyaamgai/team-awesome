from fastapi import FastAPI, HTTPException
import json
from typing import List, Dict

app = FastAPI()

# Load data from ultimate_skincare_data.json
with open("ultimate_skincare_data.json", "r") as file:
    skincare_data = json.load(file)

@app.get("/skincare-data", response_model=List[Dict])
def get_skincare_data():
    """Fetch all skincare data."""
    if not skincare_data:
        raise HTTPException(status_code=404, detail="No skincare data available.")
    return skincare_data

@app.get("/skincare-data/filter", response_model=List[Dict])
def filter_skincare_data(keyword: str):
    """Filter skincare data based on a keyword."""
    filtered_data = [item for item in skincare_data if keyword.lower() in item["description"].lower()]
    if not filtered_data:
        raise HTTPException(status_code=404, detail="No matching skincare data found.")
    return filtered_data