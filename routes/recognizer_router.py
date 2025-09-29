from typing import Annotated
from datetime import datetime, timedelta
import uuid
from fastapi import APIRouter, Body, Depends, File, Form, Request, UploadFile
from globals.rest_helper.status import STATUS_CODE
from globals.rest_helper.response import failResponse, simpleResponse, sucessResponse
from globals.router_helpers.email_helper import sendEmail, sendResetEmail
from globals.router_helpers.image_embedding_helper import (
    match_anime_character,
    save_embeddings_to_database,
)
from middlewares.auth_handling import (
    authenticate,
    create_access_token,
)
from collections import defaultdict
from models.character_recognizer_model import (
    CharacterRecogModel,
    DubbingArtistModel,
    anime_recognizer_serializer_list,
)
from config.database import character_recognizer, dubbing_artists

from schemas.provider_schema import users_serializer, user_serializer
from bson import ObjectId
from random import randint


recognizer_api_router = APIRouter()


# create user


@recognizer_api_router.post("/addDubbingArtist")
async def add_dubbing_artist(
    artist: DubbingArtistModel = Depends(DubbingArtistModel.as_form),
):
    try:
        artist_dict = artist.to_dict()

        # Insert and await the result
        result = dubbing_artists.insert_one(artist_dict)

        # Manually attach the inserted ID
        artist_dict["id"] = str(
            result.inserted_id
        )  # Convert ObjectId to string for JSON
        artist_dict.pop("_id", None)  # Just in case your to_dict includes _id

        return sucessResponse(STATUS_CODE.OK, "Artist added", artist_dict)

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@recognizer_api_router.post("/addActorOrCharacter")
async def add_anime_character(
    characterModel: CharacterRecogModel = Depends(CharacterRecogModel.as_form),
    file: UploadFile = File(...),
):
    try:
        characterModel_dict = characterModel.to_dict()

        # Insert and await the result
        random_uuid = str(uuid.uuid4())
        characterModel_dict["vector_id"] = [random_uuid]
        result = character_recognizer.insert_one(characterModel_dict)

        await save_embeddings_to_database(file, random_uuid)
        # Manually attach the inserted ID

        return simpleResponse(STATUS_CODE.OK, "character added")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@recognizer_api_router.post("/findCharacter")
async def find_anime_character(
    file: UploadFile = File(...),
):
    try:

        anime = await match_anime_character(file)
        print(anime)
        response = character_recognizer.aggregate(
            [
                {"$match": {"vector_id": {"$in": [anime["id"]]}}},
                {
                    "$lookup": {
                        "from": "dubbing_artists",
                        "localField": "dubbing_artist_id",
                        "foreignField": "_id",
                        "as": "artist",
                    }
                },
            ]
        )
        details = anime_recognizer_serializer_list(response)
        if len(details) > 0:
            results = character_recognizer.find(
                {
                    "dubbing_artist_id": ObjectId(
                        details[0].get("dubbingArtist")[0].get("id")
                    )
                }
            )

            return sucessResponse(
                STATUS_CODE.OK,
                "character fetched",
                {
                    "characterDetails": details[0],
                    "artistRoles": anime_recognizer_serializer_list(results),
                },
            )

        return failResponse(STATUS_CODE.OK, "Not found")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@recognizer_api_router.post("/attachCharacterImage")
async def attach_character_image(
    document_id: str = Form(...),
    file: UploadFile = File(...),
):
    try:
        # Generate a new UUID for this image

        # Save embedding to Qdrant
        id = await save_embeddings_to_database(file)

        # Update MongoDB document: push new vector ID into vector_id array
        result = character_recognizer.update_one(
            {"_id": ObjectId(document_id)}, {"$push": {"vector_id": id}}
        )

        if result.modified_count == 0:
            raise Exception("Character not found or vector_id not updated")

        return simpleResponse(STATUS_CODE.OK, "Image attached and vector_id added")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))
