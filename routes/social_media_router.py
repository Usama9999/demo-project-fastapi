from typing import Annotated, Optional
from datetime import datetime
from fastapi import APIRouter, Body, Depends, Query, HTTPException
from globals.rest_helper.status import STATUS_CODE
from globals.rest_helper.response import failResponse, simpleResponse, sucessResponse
from middlewares.auth_handling import authenticate
from models.social_media_model import (
    PollModel,
    PostModel,
    CommentModel,
    LikeModel,
    FollowModel,
    PostCreateModel,
    CommentCreateModel,
    PollVoteModel,
    post_serializer,
    posts_serializer,
    comment_serializer,
    comments_serializer,
    follow_serializer,
    follows_serializer,
)
from config.database import (
    posts_coll,
    comments_coll,
    likes_coll,
    follows_coll,
    user_coll,
    poll_coll,
)
from schemas.provider_schema import user_serializer
from bson import ObjectId
from pymongo import DESCENDING

social_media_router = APIRouter()


# POST ENDPOINTS
@social_media_router.post("/createPost")
async def create_post(post_data: PostCreateModel, user_id: str = Depends(authenticate)):
    try:
        post = PostModel(
            category=post_data.category,
            content=post_data.content,
            media_urls=post_data.media_urls,
            post_type=post_data.post_type,
            poll_options=post_data.poll_options,
            author_id=user_id,
        )

        post_dict = post.to_dict()
        posts_coll.insert_one(post_dict)

        return sucessResponse(STATUS_CODE.OK, "Post created successfully", {})

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.get("/posts")
async def get_posts(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        pipeline = [
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "author_id",
                    "foreignField": "_id",
                    "as": "author",
                }
            },
            {"$unwind": "$author"},
            {
                "$lookup": {
                    "from": "likes",
                    "let": {"post_id": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$post_id", "$$post_id"]},
                                        {"$eq": ["$user_id", ObjectId(user_id)]},
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "user_like",
                }
            },
            {"$addFields": {"is_liked": {"$gt": [{"$size": "$user_like"}, 0]}}},
        ]

        posts = list(posts_coll.aggregate(pipeline))

        return sucessResponse(
            STATUS_CODE.OK, "Posts fetched successfully", posts_serializer(posts)
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.get("/posts/getById")
async def get_post(post_id: str, user_id: str = Depends(authenticate)):
    try:
        pipeline = [
            {"$match": {"_id": ObjectId(post_id)}},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "author_id",
                    "foreignField": "_id",
                    "as": "author",
                }
            },
            {"$unwind": "$author"},
            {
                "$lookup": {
                    "from": "likes",
                    "let": {"post_id": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$post_id", "$$post_id"]},
                                        {"$eq": ["$user_id", ObjectId(user_id)]},
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "user_like",
                }
            },
            {"$addFields": {"is_liked": {"$gt": [{"$size": "$user_like"}, 0]}}},
        ]

        post = list(posts_coll.aggregate(pipeline))

        if not post:
            return failResponse(STATUS_CODE.OK, "Post not found")

        return sucessResponse(
            STATUS_CODE.OK, "Post fetched successfully", post_serializer(post[0])
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.get("/posts/postsByUserId")
async def get_user_posts(
    user_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    current_user_id: str = Depends(authenticate),
):
    try:
        # Check if user exists
        user = user_coll.find_one({"_id": ObjectId(user_id)})
        if not user:
            return failResponse(STATUS_CODE.OK, "User not found")

        skip = (page - 1) * limit

        pipeline = [
            {"$match": {"author_id": ObjectId(user_id)}},
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "author_id",
                    "foreignField": "_id",
                    "as": "author",
                }
            },
            {"$unwind": "$author"},
            {
                "$lookup": {
                    "from": "likes",
                    "let": {"post_id": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$post_id", "$$post_id"]},
                                        {
                                            "$eq": [
                                                "$user_id",
                                                ObjectId(current_user_id),
                                            ]
                                        },
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "user_like",
                }
            },
            {"$addFields": {"is_liked": {"$gt": [{"$size": "$user_like"}, 0]}}},
        ]

        posts = list(posts_coll.aggregate(pipeline))

        return sucessResponse(
            STATUS_CODE.OK, "User posts fetched successfully", posts_serializer(posts)
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.delete("/posts/delete")
async def delete_post(post_id: str, user_id: str = Depends(authenticate)):
    try:
        # Check if post exists and belongs to user
        post = posts_coll.find_one(
            {"_id": ObjectId(post_id), "author_id": ObjectId(user_id)}
        )

        if not post:
            return failResponse(
                STATUS_CODE.OK,
                "Post not found or you don't have permission to delete it",
            )

        # Delete the post
        posts_coll.delete_one({"_id": ObjectId(post_id)})

        # Delete associated comments and likes
        comments_coll.delete_many({"post_id": ObjectId(post_id)})
        likes_coll.delete_many({"post_id": ObjectId(post_id)})

        return simpleResponse(STATUS_CODE.OK, "Post deleted successfully")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


# LIKE ENDPOINTS
@social_media_router.post("/posts/like")
async def like_post(post_id: str, user_id: str = Depends(authenticate)):
    try:
        # Check if post exists
        post = posts_coll.find_one({"_id": ObjectId(post_id)})
        if not post:
            return failResponse(STATUS_CODE.OK, "Post not found")

        # Check if already liked
        existing_like = likes_coll.find_one(
            {"post_id": ObjectId(post_id), "user_id": ObjectId(user_id)}
        )

        if existing_like:
            return failResponse(STATUS_CODE.OK, "Post already liked")

        # Create like
        like = LikeModel(post_id=post_id, user_id=user_id)
        likes_coll.insert_one(like.to_dict())

        # Update post likes count
        posts_coll.update_one({"_id": ObjectId(post_id)}, {"$inc": {"likes_count": 1}})

        return simpleResponse(STATUS_CODE.OK, "Post liked successfully")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.delete("/posts/deleteLike")
async def unlike_post(post_id: str, user_id: str = Depends(authenticate)):
    try:
        # Check if like exists
        result = likes_coll.delete_one(
            {"post_id": ObjectId(post_id), "user_id": ObjectId(user_id)}
        )

        if result.deleted_count == 0:
            return failResponse(STATUS_CODE.OK, "Like not found")

        # Update post likes count
        posts_coll.update_one({"_id": ObjectId(post_id)}, {"$inc": {"likes_count": -1}})

        return simpleResponse(STATUS_CODE.OK, "Post unliked successfully")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


# COMMENT ENDPOINTS
@social_media_router.post("/posts/addComment")
async def create_comment(
    post_id: Annotated[str, Body(embed=True)],
    comment_data: CommentCreateModel,
    user_id: str = Depends(authenticate),
):
    try:
        # Check if post exists
        post = posts_coll.find_one({"_id": ObjectId(post_id)})
        if not post:
            return failResponse(STATUS_CODE.OK, "Post not found")

        # Create comment
        comment = CommentModel(
            post_id=post_id, author_id=user_id, content=comment_data.content
        )

        result = comments_coll.insert_one(comment.to_dict())
        posts_coll.update_one(
            {"_id": ObjectId(post_id)}, {"$inc": {"comments_count": 1}}
        )
        pipeline = [
            {"$match": {"_id": ObjectId(result.inserted_id)}},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "author_id",
                    "foreignField": "_id",
                    "as": "author",
                }
            },
            {"$unwind": "$author"},
        ]

        comments = list(comments_coll.aggregate(pipeline))
        if len(comments) < 1:
            return failResponse(STATUS_CODE.OK, "comment did not got added")

        return sucessResponse(
            STATUS_CODE.OK,
            "Comment created successfully",
            comment_serializer(comments[0]),
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.get("/posts/getPostCommentsById")
async def get_comments(
    post_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        pipeline = [
            {"$match": {"post_id": ObjectId(post_id)}},
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "author_id",
                    "foreignField": "_id",
                    "as": "author",
                }
            },
            {"$unwind": "$author"},
        ]

        comments = list(comments_coll.aggregate(pipeline))

        return sucessResponse(
            STATUS_CODE.OK,
            "Comments fetched successfully",
            comments_serializer(comments),
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


# FOLLOW ENDPOINTS
@social_media_router.post("/followUser")
async def follow_user(
    user_to_follow_id: Annotated[str, Body(embed=True)],
    user_id: str = Depends(authenticate),
):
    try:
        # Check if user exists
        user_to_follow = user_coll.find_one({"_id": ObjectId(user_to_follow_id)})
        if not user_to_follow:
            return failResponse(STATUS_CODE.OK, "User not found")

        # Check if trying to follow self
        if user_id == user_to_follow_id:
            return failResponse(STATUS_CODE.OK, "Cannot follow yourself")

        # Check if already following
        existing_follow = follows_coll.find_one(
            {
                "follower_id": ObjectId(user_id),
                "following_id": ObjectId(user_to_follow_id),
            }
        )

        if existing_follow:
            return failResponse(STATUS_CODE.OK, "Already following this user")

        # Create follow relationship
        follow = FollowModel(follower_id=user_id, following_id=user_to_follow_id)
        follows_coll.insert_one(follow.to_dict())

        return simpleResponse(STATUS_CODE.OK, "User followed successfully")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.delete("/unfollowUser")
async def unfollow_user(
    user_to_unfollow_id: Annotated[str, Body(embed=True)],
    user_id: str = Depends(authenticate),
):
    try:
        # Delete follow relationship
        result = follows_coll.delete_one(
            {
                "follower_id": ObjectId(user_id),
                "following_id": ObjectId(user_to_unfollow_id),
            }
        )

        if result.deleted_count == 0:
            return failResponse(STATUS_CODE.OK, "Not following this user")

        return simpleResponse(STATUS_CODE.OK, "User unfollowed successfully")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.get("/getFollowersById")
async def get_followers(
    user_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    current_user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        pipeline = [
            {"$match": {"following_id": ObjectId(user_id)}},
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "follower_id",
                    "foreignField": "_id",
                    "as": "userList",
                }
            },
            {"$unwind": "$userList"},
        ]

        followers = list(follows_coll.aggregate(pipeline))

        return sucessResponse(
            STATUS_CODE.OK,
            "Followers fetched successfully",
            follows_serializer(followers),
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.get("/getFollowingById")
async def get_following(
    user_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    current_user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        pipeline = [
            {"$match": {"follower_id": ObjectId(user_id)}},
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "following_id",
                    "foreignField": "_id",
                    "as": "userList",
                }
            },
            {"$unwind": "$userList"},
        ]

        following = list(follows_coll.aggregate(pipeline))

        return sucessResponse(
            STATUS_CODE.OK,
            "Following fetched successfully",
            follows_serializer(following),
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


# POLL ENDPOINTS
@social_media_router.post("/posts/addVote")
async def vote_on_poll(
    post_id: Annotated[str, Body(embed=True)],
    vote_data: PollVoteModel,
    user_id: str = Depends(authenticate),
):
    try:
        # Check if post exists and is a poll
        post = posts_coll.find_one({"_id": ObjectId(post_id), "post_type": "poll"})
        if not post:
            return failResponse(STATUS_CODE.OK, "Poll not found")

        # Check if option is valid
        if vote_data.option not in post.get("poll_options", []):
            return failResponse(STATUS_CODE.OK, "Invalid poll option")
            # Check if already liked
        existing_poll = poll_coll.find_one(
            {"post_id": ObjectId(post_id), "user_id": ObjectId(user_id)}
        )

        if existing_poll:
            return failResponse(STATUS_CODE.OK, "User already voted")

        # Create like
        poll = PollModel(post_id=post_id, user_id=user_id)
        poll_coll.insert_one(poll.to_dict())

        # Update poll votes
        posts_coll.update_one(
            {"_id": ObjectId(post_id)}, {"$inc": {f"poll_votes.{vote_data.option}": 1}}
        )

        return simpleResponse(STATUS_CODE.OK, "Vote recorded successfully")

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@social_media_router.get("/feed")
async def get_feed(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        # Get posts from followed users
        pipeline = [
            {
                "$lookup": {
                    "from": "follows",
                    "let": {"author": "$author_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$following_id", "$$author"]},
                                        {"$eq": ["$follower_id", ObjectId(user_id)]},
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "follow_info",
                }
            },
            {
                "$match": {
                    "$or": [
                        {"author_id": ObjectId(user_id)},
                        {"follow_info": {"$ne": []}},  # Followed users only
                    ]
                }
            },
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "author_id",
                    "foreignField": "_id",
                    "as": "author",
                }
            },
            {"$unwind": "$author"},
            {
                "$lookup": {
                    "from": "likes",
                    "let": {"post_id": "$_id"},
                    "pipeline": [
                        {
                            "$match": {
                                "$expr": {
                                    "$and": [
                                        {"$eq": ["$post_id", "$$post_id"]},
                                        {"$eq": ["$user_id", ObjectId(user_id)]},
                                    ]
                                }
                            }
                        }
                    ],
                    "as": "user_like",
                }
            },
            {"$addFields": {"is_liked": {"$gt": [{"$size": "$user_like"}, 0]}}},
        ]

        posts = list(posts_coll.aggregate(pipeline))

        # If no posts found (user has no posts and follows no one), get random posts
        if not posts:
            print(posts)
            random_pipeline = [
                {
                    "$match": {"author_id": {"$ne": ObjectId(user_id)}}
                },  # Exclude own posts
                {"$sample": {"size": limit}},  # Get random posts
                {
                    "$lookup": {
                        "from": "users",
                        "localField": "author_id",
                        "foreignField": "_id",
                        "as": "author",
                    }
                },
                {"$unwind": "$author"},
                {
                    "$lookup": {
                        "from": "likes",
                        "let": {"post_id": "$_id"},
                        "pipeline": [
                            {
                                "$match": {
                                    "$expr": {
                                        "$and": [
                                            {"$eq": ["$post_id", "$$post_id"]},
                                            {"$eq": ["$user_id", ObjectId(user_id)]},
                                        ]
                                    }
                                }
                            }
                        ],
                        "as": "user_like",
                    }
                },
                {"$addFields": {"is_liked": {"$gt": [{"$size": "$user_like"}, 0]}}},
            ]

            posts = list(posts_coll.aggregate(random_pipeline))
        return sucessResponse(
            STATUS_CODE.OK, "Feed fetched successfully", posts_serializer(posts)
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))
