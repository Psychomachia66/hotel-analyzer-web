from fastapi import APIRouter, HTTPException
from core.fetchHotels import fetch_hotels
from models.schemas import FetchHotelsRequest, Hotel
import json
import os

router = APIRouter(prefix="/hotels")

@router.post("/fetch")
def fetch_hotels_api(request: FetchHotelsRequest):
    # Allow city_id or city_name, but request has both; adjust if needed
    result = fetch_hotels(request.city_id, request.city_name, request.num_pages)
    return {"message": "Hotels fetched successfully", "total": result["totalHotels"]}

@router.get("/list/{city}")
def get_hotels_list(city: str):
    file_path = os.path.join("data/hotels", f"{city}_hotels.json")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Hotels not found for this city")
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    hotels = [Hotel(**h) for h in data["hotels"].values()]
    return hotels
