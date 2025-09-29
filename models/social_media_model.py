from datetime import datetime
from typing import Literal, Optional, List
from pydantic import BaseModel, Field, validator, model_validator
from bson import ObjectId
from typing import Dict

from schemas.provider_schema import user_serializer


class PostModel(BaseModel):
    content: Optional[str] = None
    media_urls: Optional[List[str]] = None
    post_type: Literal["poll", "media"]
    poll_options: Optional[List[str]] = None
    category: Literal["anime", "comics", "filme", "serien"]
    poll_votes: Optional[Dict[str, int]] = None
    author_id: str
    likes_count: int = 0
    comments_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @validator("content", "media_urls", pre=True, always=True)
    def validate_content_or_media(cls, v, values):
        post_type = values.get("post_type")
        content = values.get("content")
        media_urls = values.get("media_urls")

        if post_type == "media" and (not media_urls or len(media_urls) == 0):
            raise ValueError("At least one media URL is required for media posts")
        elif post_type == "poll":
            poll_options = values.get("poll_options")
            if not poll_options or len(poll_options) < 2:
                raise ValueError("Poll must have at least 2 options")

        return v

    def to_dict(self):
        data = self.model_dump()
        data["author_id"] = ObjectId(self.author_id)
        if self.poll_votes is None and self.post_type == "poll":
            data["poll_votes"] = {option: 0 for option in self.poll_options}
        return data


class CommentModel(BaseModel):
    post_id: str
    author_id: str
    content: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["post_id"] = ObjectId(self.post_id)
        data["author_id"] = ObjectId(self.author_id)
        return data


class LikeModel(BaseModel):
    post_id: str
    user_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["post_id"] = ObjectId(self.post_id)
        data["user_id"] = ObjectId(self.user_id)
        return data


class PollModel(BaseModel):
    post_id: str
    user_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["post_id"] = ObjectId(self.post_id)
        data["user_id"] = ObjectId(self.user_id)
        return data


class FollowModel(BaseModel):
    follower_id: str
    following_id: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["follower_id"] = ObjectId(self.follower_id)
        data["following_id"] = ObjectId(self.following_id)
        return data


class PostCreateModel(BaseModel):
    content: Optional[str] = None
    media_urls: Optional[List[str]] = None
    post_type: Literal["poll", "media"]
    category: Literal["anime", "comics", "filme", "serien"]
    poll_options: Optional[List[str]] = None

    @model_validator(mode="after")
    def validate_post(self):
        if self.post_type == "media":
            if (not self.media_urls or len(self.media_urls) == 0) and not self.content:
                raise ValueError(
                    "Media post must include content or at least one media URL"
                )

        elif self.post_type == "poll":
            if not self.poll_options or len(self.poll_options) < 2:
                raise ValueError("Poll must have at least 2 options")

        return self


class CommentCreateModel(BaseModel):
    content: str


class PollVoteModel(BaseModel):
    option: str


# Serializer functions
def post_serializer(post) -> dict:
    if not post:
        return {}
    return {
        "id": str(post["_id"]),
        "content": post.get("content"),
        "media_urls": post.get("media_urls"),
        "post_type": post.get("post_type"),
        "poll_options": post.get("poll_options"),
        "category": post.get("category"),
        "poll_votes": post.get("poll_votes"),
        "author_id": str(post.get("author_id")),
        "author": user_serializer(post.get("author")),
        "likes_count": post.get("likes_count", 0),
        "comments_count": post.get("comments_count", 0),
        "created_at": (
            post.get("created_at").isoformat() if post.get("created_at") else None
        ),
        "updated_at": (
            post.get("updated_at").isoformat() if post.get("updated_at") else None
        ),
        "is_liked": post.get("is_liked", False),
    }


def posts_serializer(posts) -> list:
    return [post_serializer(post) for post in posts]


def comment_serializer(comment) -> dict:
    if not comment:
        return {}
    return {
        "id": str(comment["_id"]),
        "userDetails": user_serializer(comment.get("author")),
        "content": comment["content"],
        "created_at": (
            comment["created_at"].isoformat() if comment.get("created_at") else None
        ),
        "updated_at": (
            comment["updated_at"].isoformat() if comment.get("updated_at") else None
        ),
    }


def comments_serializer(comments) -> list:
    return [comment_serializer(comment) for comment in comments]


def follow_serializer(follow) -> dict:
    if not follow:
        return {}
    return user_serializer(follow.get("userList"))


def follows_serializer(follows) -> list:
    return [follow_serializer(follow) for follow in follows]
