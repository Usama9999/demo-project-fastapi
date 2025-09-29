from typing import List
from dotenv import load_dotenv
from fastapi import APIRouter, File, UploadFile, Depends, HTTPException
from globals.rest_helper.status import STATUS_CODE
from globals.rest_helper.response import failResponse, sucessResponse
from middlewares.auth_handling import authenticate
import cloudinary
import cloudinary.uploader
import os
from io import BytesIO

general_router = APIRouter()
load_dotenv()

# Configure Cloudinary
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
)

# Allowed file types
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/heic"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/mov"}
ALLOWED_AUDIO_TYPES = {"audio/mp3", "audio/mp4", "audio/wav", "audio/mpeg"}
ALLOWED_TYPES = ALLOWED_IMAGE_TYPES.union(ALLOWED_VIDEO_TYPES).union(
    ALLOWED_AUDIO_TYPES
)

# Max file size (50MB)
MAX_FILE_SIZE = 50 * 1024 * 1024


def validate_file(file: UploadFile) -> bool:
    """Validate file type and size"""
    print(file.content_type)
    if file.content_type not in ALLOWED_TYPES:
        return False
    return True


@general_router.post("/upload")
async def upload_media(
    file: UploadFile = File(...), user_id: str = Depends(authenticate)
):
    """
    Upload a single image or video to Cloudinary
    Returns the secure URL of the uploaded file
    """
    try:
        # Validate file
        if not validate_file(file):
            return failResponse(
                STATUS_CODE.BAD_REQUEST,
                f"Invalid file type. Allowed types: {', '.join(ALLOWED_TYPES)}",
            )

        # Read file content
        contents = await file.read()

        # Check file size
        if len(contents) > MAX_FILE_SIZE:
            return failResponse(
                STATUS_CODE.BAD_REQUEST, "File size too large. Maximum size is 50MB"
            )

        # Determine resource type

        if file.content_type in ALLOWED_VIDEO_TYPES:
            resource_type = "video"
            media_type = "video"
        elif file.content_type in ALLOWED_IMAGE_TYPES:
            resource_type = "image"
            media_type = "image"
        else:
            resource_type = "video"
            media_type = "audio"

        # Upload to Cloudinary
        upload_result = cloudinary.uploader.upload(
            BytesIO(contents),
            resource_type=resource_type,
            folder=f"dubbler/{media_type}s",  # Organize in folders
        )

        return sucessResponse(
            STATUS_CODE.OK,
            "File uploaded successfully",
            {
                "url": upload_result["secure_url"],
                "public_id": upload_result["public_id"],
                "resource_type": resource_type,
            },
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, f"Upload failed: {str(e)}")


@general_router.delete("/delete")
async def delete_media(
    public_id: str,
    resource_type: str = "image",  # "image" or "video"
    user_id: str = Depends(authenticate),
):
    """
    Delete a media file from Cloudinary using its public_id
    """
    try:
        # Validate resource type
        if resource_type not in ["image", "video"]:
            return failResponse(
                STATUS_CODE.BAD_REQUEST,
                "Invalid resource type. Must be 'image' or 'video'",
            )

        # Delete from Cloudinary
        result = cloudinary.uploader.destroy(public_id, resource_type=resource_type)

        if result.get("result") == "ok":
            return sucessResponse(
                STATUS_CODE.OK,
                "File deleted successfully",
                {"public_id": public_id, "result": result["result"]},
            )
        else:
            return failResponse(
                STATUS_CODE.BAD_REQUEST,
                f"Failed to delete file: {result.get('result', 'Unknown error')}",
            )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, f"Delete failed: {str(e)}")
