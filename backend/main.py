from fastapi import FastAPI
from routers import hotel, comment, analysis
import os
import shutil

app = FastAPI()

# Create data folders if not exist
os.makedirs("data/hotels", exist_ok=True)
os.makedirs("data/comments", exist_ok=True)

# Optional: Clear data on startup for true temporariness (uncomment if needed)
# def clear_data():
#     for folder in ["data/hotels", "data/comments"]:
#         for filename in os.listdir(folder):
#             file_path = os.path.join(folder, filename)
#             if os.path.isfile(file_path):
#                 os.unlink(file_path)

# @app.on_event("startup")
# def startup():
#     clear_data()

app.include_router(hotel.router)
app.include_router(comment.router)
app.include_router(analysis.router)
