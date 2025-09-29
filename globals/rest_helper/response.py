from fastapi import HTTPException
from fastapi.responses import JSONResponse

from globals.rest_helper.status import STATUS_CODE


def sucessResponse(status: int, message: str, result):
    content_data = {"status": True, "message": message, "result": result}
    return JSONResponse(content=content_data, status_code=status)


def simpleResponse(status: int, message: str):
    content_data = {"status": True, "message": message}
    return JSONResponse(content=content_data, status_code=status)


def failResponse(status: int, message: str, details: str | None = None):
    content_data = {"status": False, "message": message}
    if details:
        content_data["detailed_maessage"] = details
    return JSONResponse(content=content_data, status_code=status)


def AuthResponse():
    content_data = {
        "status": False,
        "message": "You are Unauthorized to perform this action",
    }
    raise HTTPException(status_code=STATUS_CODE.UNAUTHORIZED, detail=content_data)


def errorResponse(status: int, message: str):
    content_data = {"status": False, "message": message}
    return JSONResponse(content=content_data, status_code=status)
