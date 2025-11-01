from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import imagehash
from PIL import Image
import requests
from io import BytesIO
import json
from datetime import datetime
import os

app = FastAPI()

DB_FILE = "fingerprints.json"

# Ensure database file exists
if not os.path.exists(DB_FILE):
    with open(DB_FILE, "w") as f:
        json.dump({}, f)

class ImageRequest(BaseModel):
    image_url: str

def load_db():
    with open(DB_FILE, "r") as f:
        return json.load(f)

def save_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=4)

@app.post("/check_image")
def check_image(req: ImageRequest):
    try:
        # Download image
        response = requests.get(req.image_url)
        if response.status_code != 200:
            raise HTTPException(status_code=400, detail="Could not download image")

        # Compute hash
        img = Image.open(BytesIO(response.content))
        hash_val = str(imagehash.average_hash(img))

        # Load and check DB
        db = load_db()

        if hash_val in db:
            return {
                "message": "Duplicate image found!",
                "first_seen": db[hash_val]["timestamp"],
                "original_url": db[hash_val]["url"]
            }

        # Otherwise save it
        db[hash_val] = {
            "url": req.image_url,
            "timestamp": datetime.now().isoformat()
        }
        save_db(db)

        return {"message": "New image stored successfully", "hash": hash_val}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
