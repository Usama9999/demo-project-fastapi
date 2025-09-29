from ast import Dict
from datetime import datetime
from typing import Literal, Optional
from fastapi import Form
from pydantic import BaseModel, PrivateAttr
from bson import ObjectId


class CharacterRecogModel(BaseModel):
    character_name: str
    info: str
    voice_samples: Optional[list | None] = None
    genre_name: str
    character_picture: str | None
    genre_type: Literal["anime", "series", "drama", "tvshow", "comic", "movie"]
    _vector_id: list | None = PrivateAttr(default_factory=lambda: None)
    dubbing_artist_id: list

    def to_dict(self):
        data = self.model_dump()
        data["dubbing_artist_id"] = self.dubbing_artist_id
        data["vector_id"] = [self._vector_id]
        return data

    @classmethod
    def as_form(
        cls,
        character_name: str = Form(...),
        info: str = Form(...),
        voice_samples: Optional[list | None] = Form(None),
        genre_name: str = Form(...),
        character_picture: Optional[str | None] = Form(None),
        genre_type: Literal[
            "anime", "series", "drama", "tvshow", "comic", "movie"
        ] = Form(...),
        dubbing_artist_id: str = Form(...),
    ):
        return cls(
            character_name=character_name,
            info=info,
            voice_samples=voice_samples,
            genre_name=genre_name,
            character_picture=character_picture,
            genre_type=genre_type,
            dubbing_artist_id=[ObjectId(dubbing_artist_id)],
        )


class DubbingArtistModel(BaseModel):
    artist_name: str
    description: str
    language_code: Optional[str] = (None,)
    artist_picture: Optional[str] = (None,)
    youtube_url: Optional[str] = None
    instagram_profile_url: Optional[str] = None
    country: Optional[str] = None

    def to_dict(self):
        data = self.model_dump()
        return data

    @classmethod
    def as_form(
        cls,
        artist_name: str = Form(...),
        description: str = Form(...),  # optional
        language_code: Optional[str] = Form(None),
        artist_picture: Optional[str] = Form(None),
        youtube_url: Optional[str] = Form(None),  # ✅ now optional
        instagram_profile_url: Optional[str] = Form(None),
        country: Optional[str] = Form(None),
    ):
        return cls(
            artist_name=artist_name,
            description=description,
            language_code=language_code,
            artist_picture=artist_picture,
            youtube_url=youtube_url,
            instagram_profile_url=instagram_profile_url,
            country=country,
        )


def dubbing_artist_serializer_list(templates) -> list:
    return [dubbing_artist_serializer(template) for template in templates]


def dubbing_artist_serializer(doc) -> dict:
    if not doc:
        return {}
    else:
        return {
            "id": str(doc["_id"]),
            "artist_name": doc.get("artist_name"),
            "artist_picture": doc.get("artist_picture"),
            "language_code": doc.get("language_code"),
            "description": doc.get("description"),
            "youtube_url": doc.get("youtube_url"),
            "instagram_profile_url": doc.get("instagram_profile_url"),
            "country": doc.get("country"),
        }


def anime_recognizer_serializer(doc) -> dict:
    if not doc:
        return {}
    else:

        return {
            "id": str(doc["_id"]),
            "dubbingArtist": (
                dubbing_artist_serializer_list(doc.get("artist"))
                if doc.get("artist") is not None
                else None
            ),
            "characterName": doc["character_name"],
            "info": doc["info"],
            "voice_samples": doc["voice_samples"],
            "genre_name": doc["genre_name"],
            "character_picture": doc["character_picture"],
            "genre_type": doc["genre_type"],
            "vector_id": doc["vector_id"],
        }


def anime_recognizer_serializer_list(templates) -> list:
    return [anime_recognizer_serializer(template) for template in templates]
