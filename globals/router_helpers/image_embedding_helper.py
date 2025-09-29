from pymongo import MongoClient
from fastapi import UploadFile, HTTPException
import torch
from transformers import CLIPProcessor, CLIPModel
from PIL import Image
import io
import uuid
from config.database import characters_embeddings


clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")


async def save_embeddings_to_database(image: UploadFile):
    try:
        contents = await image.read()
        pil_image = Image.open(io.BytesIO(contents)).convert("RGB")

        # Get CLIP embeddings
        inputs = clip_processor(images=pil_image, return_tensors="pt")
        with torch.no_grad():
            embeddings = clip_model.get_image_features(**inputs)
            embeddings = embeddings / embeddings.norm(p=2, dim=-1, keepdim=True)
            vector = embeddings.squeeze().tolist()

        # Save into MongoDB
        result = characters_embeddings.insert_one(
            {"vector": vector},
        )

        return str(result.inserted_id)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding error: {str(e)}")


async def match_anime_character(file: UploadFile):
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")

        # Generate embedding
        inputs = clip_processor(images=image, return_tensors="pt")
        with torch.no_grad():
            embedding = clip_model.get_image_features(**inputs)
            embedding = embedding / embedding.norm(p=2, dim=-1, keepdim=True)
            vector = embedding.squeeze().tolist()

        # MongoDB Vector Search
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "default",  # name of your Atlas index
                    "path": "vector",
                    "queryVector": vector,
                    "numCandidates": 100,
                    "limit": 1,
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "score": {"$meta": "vectorSearchScore"},
                }
            },
        ]

        results = list(characters_embeddings.aggregate(pipeline))

        if results:
            return {
                "id": str(results[0]["_id"]),
                "score": results[0]["score"],
                "message": "Most similar anime character found",
            }
        else:
            return {"message": "No match found", "score": None}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")
