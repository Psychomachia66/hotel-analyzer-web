from fastapi import APIRouter, HTTPException
from core.fetchComments import fetch_hotel_all_comments
from models.schemas import FetchCommentsRequest
import os
import json

router = APIRouter(prefix="/comments")

@router.post("/fetch/{hotel_id}")
def fetch_comments_api(hotel_id: int, request: FetchCommentsRequest):
    output_file = os.path.join("data/comments", f"hotel_{hotel_id}.json")
    result = fetch_hotel_all_comments(hotel_id, request.max_pages, output_file=output_file)
    if result["totalComments"] == 0:
        raise HTTPException(status_code=404, detail="No comments found")
    return {"message": "Comments fetched successfully", "total": result["totalComments"]}

@router.get("/list/{hotel_id}")
def get_comments_list(hotel_id: int):
    file_path = os.path.join("data/comments", f"hotel_{hotel_id}.json")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Comments not found")
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["comments"]
