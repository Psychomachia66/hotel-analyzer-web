from pydantic import BaseModel

class FetchHotelsRequest(BaseModel):
    city_id: int
    city_name: str
    num_pages: int = 5

class FetchCommentsRequest(BaseModel):
    max_pages: int = 10

class Hotel(BaseModel):
    hotelId: str
    hotelName: str
    hotelNameEn: str
    star: int
    score: str
    commentCount: int
    address: str
    zone: str
    positionDesc: str
    images: list[str]
    isAdHotel: bool

class Comment(BaseModel):
    content: str
    rating: int
    createDate: str
    isHelpful: int
    replyContent: str

class AnalysisResult(BaseModel):
    overall: dict
    categories: dict
    sentiment_distribution: dict
    top_keywords: list
    trend_data: dict
