import json


def user_serializer(user) -> dict:

    if not user:
        return {}
    else:
        return {
            "id": str(user.get("_id")),
            "full_name": user.get("full_name"),
            "account_type": user.get("account_type", "individual"),
            "email": user.get("email"),
            "username": user.get("username"),
            "image": user.get("image"),
            "role": user.get("role") if user.get("role") is not None else "user",
            "email": user.get("email"),
            "verified": user.get("verified"),
        }


def users_serializer(users) -> list:
    return [user_serializer(user) for user in users]
