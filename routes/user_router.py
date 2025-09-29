from typing import Annotated, Literal
from datetime import datetime, timedelta
from bson import ObjectId
from fastapi import APIRouter, Body, Depends, Request
from globals.rest_helper.status import STATUS_CODE
from globals.rest_helper.response import failResponse, simpleResponse, sucessResponse
from globals.router_helpers.email_helper import sendEmail, sendResetEmail
from middlewares.auth_handling import (
    authenticate,
    create_access_token,
)
from collections import defaultdict
from passlib.context import CryptContext

from models.user_model import UserModel
from config.database import (
    follows_coll,
    user_coll,
)

from schemas.provider_schema import users_serializer, user_serializer

from random import randint


def random_with_N_digits(n):
    range_start = 10 ** (n - 1)
    range_end = (10**n) - 1
    return randint(range_start, range_end)


user_api_router = APIRouter()

# create user


@user_api_router.post("/signup")
async def auth(user: UserModel):
    try:
        if user.type == "email":
            _user = user_coll.find_one({"email": user.email, "type": "email"})
            if _user:
                return failResponse(
                    STATUS_CODE.OK, "An account with this email already exists"
                )
            existing_username = user_coll.find_one({"username": user.username})
            if existing_username:
                return failResponse(STATUS_CODE.OK, "Username is already taken")
            else:
                pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
                user.password = pwd_context.hash(user.password)
                otp = random_with_N_digits(6)
                user_dict = user.to_dict()
                user_dict["otp"] = otp
                _id = user_coll.insert_one(user_dict)
                _user = user_coll.find_one({"_id": _id.inserted_id})
                return sucessResponse(
                    STATUS_CODE.OK,
                    "User Fetched",
                    {
                        "accessToken": create_access_token(
                            str(_user["_id"]), role=str(_user["role"])
                        ),
                        "user": user_serializer(_user),
                    },
                )

        return failResponse(STATUS_CODE.BAD_REQUEST, "only email is supported")
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.post("/socialAuth")
async def auth(user: UserModel):
    try:
        if user.type == "social":
            _user = user_coll.find_one({"socialId": user.socialId, "type": "social"})
            if _user:
                return sucessResponse(
                    STATUS_CODE.OK,
                    "User Login successfully",
                    {
                        "accessToken": create_access_token(
                            str(_user["_id"]), role=str(_user["role"])
                        ),
                        "user": user_serializer(_user),
                    },
                )
            else:
                user_dict = user.to_dict()
                _id = user_coll.insert_one(user_dict)
                _user = user_coll.find_one({"_id": _id.inserted_id})

                return sucessResponse(
                    STATUS_CODE.OK,
                    "User Fetched",
                    {
                        "accessToken": create_access_token(
                            str(_user["_id"]), role=str(_user["role"])
                        ),
                        "user": user_serializer(_user),
                    },
                )
        return failResponse(STATUS_CODE.BAD_REQUEST, "only social is supported")
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.post("/login")
async def login(
    email: Annotated[str, Body(embed=True)], password: Annotated[str, Body(embed=True)]
):
    try:

        _user = user_coll.find_one({"email": email, "type": "email"})
        if not _user:
            return failResponse(STATUS_CODE.OK, "Email or password is incorrect")
        else:
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
            if not pwd_context.verify(password, _user["password"]):
                return failResponse(STATUS_CODE.OK, "Email or password is incorrect")
            else:
                return sucessResponse(
                    STATUS_CODE.OK,
                    "User Login successfully",
                    {
                        "accessToken": create_access_token(
                            str(_user["_id"]), role=str(_user["role"])
                        ),
                        "user": user_serializer(_user),
                    },
                )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.post("/verify_otp")
async def verify_email(
    email: Annotated[str, Body(embed=True)], otp: Annotated[int, Body(embed=True)]
):
    try:
        _user = user_coll.find_one({"email": email, "type": "email"})
        if not _user:
            return failResponse(STATUS_CODE.OK, "Email does not exist")
        else:
            print(_user["otp"])
            if not _user["otp"] or _user["otp"] is None:
                return failResponse(STATUS_CODE.BAD_REQUEST, "Invliad OTP")
            else:
                print(otp)
                if int(_user["otp"]) == otp:
                    user_coll.find_one_and_update(
                        {"_id": ObjectId(str(_user["_id"]))},
                        {"$set": {"otp": None}},
                        upsert=True,
                    )
                    return simpleResponse(STATUS_CODE.OK, "OTP verified")
                else:
                    return failResponse(STATUS_CODE.OK, "Invalid OTP")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.post("/resetPassword")
async def reset_password(email: Annotated[str, Body(embed=True)]):
    try:
        _user = user_coll.find_one({"email": email, "type": "email"})
        if not _user:
            return failResponse(STATUS_CODE.OK, "Email does not exist")
        else:
            otp = random_with_N_digits(6)
            user_dict = user_serializer(_user)
            user_coll.find_one_and_update(
                {"_id": ObjectId(str(_user["_id"]))},
                {"$set": {"otp": otp}},
                upsert=True,
            )
            await sendResetEmail(user_dict["email"], user_dict["full_name"], otp=otp)
            return simpleResponse(
                STATUS_CODE.OK,
                "Please check your email address. We have send an otp to reset your password",
            )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.post("/updatePassword")
async def reset_password(
    email: Annotated[str, Body(embed=True)], password: Annotated[str, Body(embed=True)]
):
    try:
        _user = user_coll.find_one({"email": email, "type": "email"})
        if not _user:
            return failResponse(STATUS_CODE.OK, "Email does not exist")
        else:

            if password == "" or len(password) < 7:
                return failResponse(
                    STATUS_CODE.OK, "Password must be atleast 8 character"
                )
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
            print(str(_user["_id"]))
            password = pwd_context.hash(password)
            print(password)
            user_coll.find_one_and_update(
                {"_id": ObjectId(str(_user["_id"]))}, {"$set": {"password": password}}
            )
            return sucessResponse(
                STATUS_CODE.OK,
                "Updated successfully",
                {},
            )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.put("/changePassword")
async def update(
    oldPassword: Annotated[str, Body(embed=True)],
    newPassword: Annotated[str, Body(embed=True)],
    userId: str = Depends(authenticate),
):
    try:
        toUpdate = {}
        if len(newPassword) < 8:
            return failResponse(STATUS_CODE.OK, "password must contains 8 characters")
        # if oldPassword != "" and oldPassword is not None:
        _user = user_coll.find_one({"_id": ObjectId(userId), "type": "email"})
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        if not pwd_context.verify(oldPassword, _user["password"]):
            return failResponse(STATUS_CODE.OK, "Incorrect old password")
        else:
            toUpdate["password"] = pwd_context.hash(newPassword)
        user_coll.find_one_and_update(
            {"_id": ObjectId(userId)}, {"$set": toUpdate}, upsert=True
        )
        return sucessResponse(
            STATUS_CODE.OK,
            "Updated successfully",
            {},
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.get("/profileById")
async def get_user_profile(user_id: str, current_user_id: str = Depends(authenticate)):
    try:
        # Check if user exists
        user = user_coll.find_one({"_id": ObjectId(user_id)})
        if not user:
            return failResponse(STATUS_CODE.OK, "User not found")

        # Get follower count
        followers_count = follows_coll.count_documents(
            {"following_id": ObjectId(user_id)}
        )

        # Get following count
        following_count = follows_coll.count_documents(
            {"follower_id": ObjectId(user_id)}
        )

        # Check if current user is following this user
        is_following = (
            follows_coll.find_one(
                {
                    "follower_id": ObjectId(current_user_id),
                    "following_id": ObjectId(user_id),
                }
            )
            is not None
        )

        user_profile = {
            **user_serializer(user),
            "followers_count": followers_count,
            "following_count": following_count,
            "is_following": is_following,
            "is_own_profile": str(user["_id"]) == current_user_id,
        }

        return sucessResponse(
            STATUS_CODE.OK, "User profile fetched successfully", user_profile
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@user_api_router.get("/search")
async def search_users(
    query: str,
    type: Literal["individual", "community"],
    current_user_id: str = Depends(authenticate),
):
    try:
        if not query or len(query.strip()) < 2:
            return failResponse(
                STATUS_CODE.BAD_REQUEST, "Search query must be at least 2 characters"
            )

        pipeline = [
            {
                "$search": {
                    "index": "default",  # 🔑 Atlas Search index name
                    "compound": {
                        "must": [
                            {
                                "autocomplete": {
                                    "query": query,
                                    "path": "username",
                                    "fuzzy": {"maxEdits": 1},
                                }
                            },
                            {
                                "autocomplete": {
                                    "query": query,
                                    "path": "full_name",
                                    "fuzzy": {"maxEdits": 1},
                                }
                            },
                        ]
                    },
                }
            },
            {
                "$match": {
                    "_id": {"$ne": ObjectId(current_user_id)},
                    "account_type": type,
                }
            },
            {"$project": {"password": 0, "otp": 0}},
        ]

        users = list(user_coll.aggregate(pipeline))

        return sucessResponse(
            STATUS_CODE.OK,
            "found users",
            users_serializer(users),
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))
