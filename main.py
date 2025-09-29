import os
from fastapi.exceptions import HTTPException
from fastapi.routing import RequestValidationError as RequestValidationException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware

from routes.user_router import user_api_router
from routes.recognizer_router import recognizer_api_router
from routes.social_media_router import social_media_router
from routes.social_media_router import social_media_router
from routes.general_router import general_router
from routes.games_router import gaming_router

import uvicorn
from middlewares.exception_handling import (
    custom_exception_handler,
    custom_exception_handler_global,
    custom_exception_handler_http,
)
from globals.rest_helper.routes import ROUTE
from fastapi import FastAPI
from dotenv import load_dotenv
from fastapi.openapi.utils import get_openapi

load_dotenv()

app = FastAPI()


@app.exception_handler(RequestValidationException)
async def validation_exception_handler(request, exc):

    return custom_exception_handler(request, exc)


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return custom_exception_handler_http(request, exc)


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return custom_exception_handler_global(request, exc)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

app.include_router(user_api_router, prefix=ROUTE.PROVIDER, tags=["User"])
app.include_router(
    recognizer_api_router, prefix=ROUTE.characterRecog, tags=["Character Recognition"]
)
app.include_router(
    social_media_router, prefix=ROUTE.SOCIAL_MEDIA, tags=["Social Media"]
)
app.include_router(general_router, prefix=ROUTE.GENERAL, tags=["General"])
app.include_router(gaming_router, prefix=ROUTE.GAMES, tags=["Gaming System"])

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
