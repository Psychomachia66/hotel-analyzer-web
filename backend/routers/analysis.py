from fastapi import APIRouter, HTTPException
from core.analyzer import analyze_hotel_comments, get_sentiment_trend_data, generate_wordcloud, preprocess_comments
from models.schemas import AnalysisResult
import json
import os
import base64
from io import BytesIO

router = APIRouter(prefix="/analysis")

@router.get("/{hotel_id}")
def get_analysis(hotel_id: int):
    file_path = os.path.join("data/comments", f"hotel_{hotel_id}.json")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Comments not found")
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    comments = data["comments"]
    if not comments:
        return {"message": "No comments available for analysis"}
    result = analyze_hotel_comments(comments)

    # Add base64 wordclouds to result
    result['overall']['wordcloud_positive'] = generate_wordcloud(result['overall']['pos_texts'], positive=True)
    result['overall']['wordcloud_negative'] = generate_wordcloud(result['overall']['neg_texts'], positive=False)

    # For categories
    for cat in result['categories']:
        result['categories'][cat]['wordcloud_positive'] = generate_wordcloud(result['categories'][cat]['pos_texts'], positive=True)
        result['categories'][cat]['wordcloud_negative'] = generate_wordcloud(result['categories'][cat]['neg_texts'], positive=False)

    return result
