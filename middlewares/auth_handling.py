from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional
import jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
import os
from functools import partial

from globals.rest_helper.response import AuthResponse, errorResponse
from globals.rest_helper.status import STATUS_CODE
from fastapi import Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

security = HTTPBearer(auto_error=False)


def create_access_token(id: str, role: str | None = "user"):
    to_encode = {"id": id, "role": role}
    expire = datetime.utcnow() + timedelta(days=30)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, os.environ.get("SECRET_KEY"), algorithm=os.environ.get("ALGORITHM")
    )
    return encoded_jwt


def authenticate(credentials: HTTPAuthorizationCredentials = Security(security)):

    msg = {
        "status": "fail",
        "message": "You are Unauthorized to perform this action",
    }
    try:
        token = credentials.credentials
        payload = jwt.decode(
            token,
            os.environ.get("SECRET_KEY"),
            algorithms=[os.environ.get("ALGORITHM")],
        )
        return payload["id"]
    except Exception as e:
        raise HTTPException(status_code=STATUS_CODE.UNAUTHORIZED, detail=msg)


def authenticateAdmin(credentials: HTTPAuthorizationCredentials = Security(security)):
    token = credentials.credentials
    msg = {
        "status": "fail",
        "message": "You are Unauthorized to perform this action",
    }
    try:
        payload = jwt.decode(
            token,
            os.environ.get("SECRET_KEY"),
            algorithms=[os.environ.get("ALGORITHM")],
        )
        if payload["role"] != "admin":
            raise HTTPException(status_code=STATUS_CODE.UNAUTHORIZED, detail=msg)
        return payload["id"]
    except Exception as e:
        raise HTTPException(status_code=STATUS_CODE.UNAUTHORIZED, detail=msg)


authenticate_admin_only = partial(authenticate, adminOnly=True)
