from typing import Annotated, Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Body, Depends, Query, HTTPException
from globals.rest_helper.status import STATUS_CODE
from globals.rest_helper.response import failResponse, simpleResponse, sucessResponse
from middlewares.auth_handling import authenticate
from models.gaming_models import (
    DAILY_FREE_COINS,
    GameTypeModel,
    get_game_content_model,
    GameSessionModel,
    UserGameStatsModel,
    GameResultModel,
    RankType,
    DailyCoinsClaimModel,
    RANKS,
    GAME_COSTS,
    get_rank_from_points,
    calculate_points_change,
    get_rank_up_reward,
    game_type_serializer,
    game_types_serializer,
    game_content_serializer,
    game_contents_serializer,
    game_session_serializer,
    game_sessions_serializer,
    user_game_stats_serializer,
    game_result_serializer,
)
from config.database import (
    game_types_coll,
    get_game_content_collection,
    game_sessions_coll,
    user_game_stats_coll,
    game_results_coll,
    daily_coins_claims_coll,
    user_coll,
)
from schemas.provider_schema import user_serializer
from bson import ObjectId
from pymongo import DESCENDING
import random

gaming_router = APIRouter()


# ADMIN ENDPOINTS - Game Type Management
@gaming_router.post("/admin/game-types")
async def create_game_type(
    game_type_data: GameTypeModel, admin_id: str = Depends(authenticate)
):
    try:
        # Check if game type already exists
        existing = game_types_coll.find_one({"name": game_type_data.name})
        if existing:
            return failResponse(
                STATUS_CODE.OK,
                "Spieltyp mit diesem Namen existiert bereits",  # Game type with this name already exists
            )

        # Validate collection name format
        if (
            not game_type_data.collection_name.replace("_", "")
            .replace(" ", "")
            .isalnum()
        ):
            return failResponse(
                STATUS_CODE.OK,
                "Der Sammlungsname darf nur Buchstaben, Zahlen, Leerzeichen und Unterstriche enthalten",  # Collection name must contain only letters, numbers, spaces and underscores
            )
        result = game_types_coll.insert_one(game_type_data.to_dict())
        game_type = game_types_coll.find_one({"_id": result.inserted_id})

        return sucessResponse(
            STATUS_CODE.OK,
            "Spieltyp erfolgreich erstellt",  # Game type created successfully
            game_type_serializer(game_type),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/admin/game-types")
async def get_game_types(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    admin_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit
        game_types = list(
            game_types_coll.find()
            .skip(skip)
            .limit(limit)
            .sort("created_at", DESCENDING)
        )

        return sucessResponse(
            STATUS_CODE.OK,
            "Spieltypen erfolgreich abgerufen",  # Game types fetched successfully
            game_types_serializer(game_types),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.put("/admin/game-types")
async def update_game_type(
    game_type_id: str,
    name: Annotated[Optional[str], Body(embed=True)] = None,
    image: Annotated[Optional[str], Body(embed=True)] = None,
    description: Annotated[Optional[str], Body(embed=True)] = None,
    is_active: Annotated[Optional[bool], Body(embed=True)] = True,
    admin_id: str = Depends(authenticate),
):
    try:
        update_data = {
            "updated_at": datetime.utcnow(),
        }
        if name:
            update_data["name"] = name
        if description:
            update_data["description"] = description
        if image:
            update_data["image"] = image
        if is_active:
            update_data["is_active"] = is_active

        result = game_types_coll.update_one(
            {"_id": ObjectId(game_type_id)}, {"$set": update_data}
        )

        if result.matched_count == 0:
            return failResponse(
                STATUS_CODE.OK, "Spieltyp nicht gefunden"
            )  # Game type not found

        game_type = game_types_coll.find_one({"_id": ObjectId(game_type_id)})
        return sucessResponse(
            STATUS_CODE.OK,
            "Spieltyp erfolgreich aktualisiert",  # Game type updated successfully
            game_type_serializer(game_type),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.delete("/admin/game-types/{game_type_id}")
async def delete_game_type(game_type_id: str, admin_id: str = Depends(authenticate)):
    try:
        # Get game type to find its collection
        game_type = game_types_coll.find_one({"_id": ObjectId(game_type_id)})
        if not game_type:
            return failResponse(
                STATUS_CODE.OK, "Spieltyp nicht gefunden"
            )  # Game type not found

        # Get the specific collection for this game type
        content_coll = get_game_content_collection(game_type["collection_name"])

        # Check if game type has content
        content_count = content_coll.count_documents(
            {"game_type_id": ObjectId(game_type_id)}
        )
        if content_count > 0:
            return failResponse(
                STATUS_CODE.OK,
                f"Spieltyp kann nicht gelöscht werden. Es gibt {content_count} Inhalte. Bitte löschen Sie zuerst die Inhalte.",  # Cannot delete game type. It has {content_count} content items. Delete content first.
            )

        result = game_types_coll.delete_one({"_id": ObjectId(game_type_id)})
        if result.deleted_count == 0:
            return failResponse(
                STATUS_CODE.OK, "Spieltyp nicht gefunden"
            )  # Game type not found

        return simpleResponse(
            STATUS_CODE.OK, "Spieltyp erfolgreich gelöscht"
        )  # Game type deleted successfully
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


# ADMIN ENDPOINTS - Game Content Management
@gaming_router.post("/admin/game-content")
async def create_game_content(
    game_type_id: Annotated[str, Body(embed=True)],
    content_data: Annotated[dict, Body(embed=True)],
    admin_id: str = Depends(authenticate),
):
    try:
        # Verify game type exists
        game_type = game_types_coll.find_one({"_id": ObjectId(game_type_id)})
        if not game_type:
            return failResponse(
                STATUS_CODE.OK, "Spieltyp nicht gefunden"
            )  # Game type not found

        # Get the appropriate content model based on game type
        ContentModel = get_game_content_model(game_type["collection_name"])

        # Add game_type_id to content_data
        content_data["game_type_id"] = game_type_id

        # Validate content data with the appropriate model
        try:
            validated_content = ContentModel(**content_data)
        except Exception as validation_error:
            return failResponse(
                STATUS_CODE.BAD_REQUEST,
                f"Validierungsfehler: {str(validation_error)}",  # Validation error: {str(validation_error)}
            )

        # Get the specific collection for this game type
        content_coll = get_game_content_collection(game_type["collection_name"])

        result = content_coll.insert_one(validated_content.to_dict())
        content = content_coll.find_one({"_id": result.inserted_id})

        return sucessResponse(
            STATUS_CODE.OK,
            "Spielinhalt erfolgreich erstellt",  # Game content created successfully
            game_content_serializer(content),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/admin/game-content")
async def get_game_content(
    game_type_id: Optional[str] = None,
    rank: Optional[RankType] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    admin_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit
        filter_query = {}

        if game_type_id:
            filter_query["game_type_id"] = ObjectId(game_type_id)
        if rank:
            filter_query["rank"] = rank

        # If game_type_id is provided, get content from specific collection
        if game_type_id:
            game_type = game_types_coll.find_one({"_id": ObjectId(game_type_id)})
            if not game_type:
                return failResponse(
                    STATUS_CODE.OK, "Spieltyp nicht gefunden"
                )  # Game type not found

            content_coll = get_game_content_collection(game_type["collection_name"])
            contents = list(
                content_coll.find(filter_query)
                .skip(skip)
                .limit(limit)
                .sort("created_at", DESCENDING)
            )
        else:
            # Get content from all game types
            contents = []
            game_types = list(game_types_coll.find({"is_active": True}))

            for game_type in game_types:
                content_coll = get_game_content_collection(game_type["collection_name"])
                type_contents = list(
                    content_coll.find(filter_query)
                    .skip(skip)
                    .limit(limit)
                    .sort("created_at", DESCENDING)
                )
                contents.extend(type_contents)

        return sucessResponse(
            STATUS_CODE.OK,
            "Spielinhalte erfolgreich abgerufen",  # Game content fetched successfully
            game_contents_serializer(contents),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.put("/admin/game-content")
async def update_game_content(
    content_id: str,
    game_type_id: Annotated[str, Body(embed=True)],
    content_data: Annotated[dict, Body(embed=True)],
    admin_id: str = Depends(authenticate),
):
    try:
        # Verify game type exists
        game_type = game_types_coll.find_one({"_id": ObjectId(game_type_id)})
        if not game_type:
            return failResponse(
                STATUS_CODE.OK, "Spieltyp nicht gefunden"
            )  # Game type not found

        # Get the appropriate content model and collection
        ContentModel = get_game_content_model(game_type["name"])
        content_coll = get_game_content_collection(game_type["collection_name"])

        # Add game_type_id to content_data
        content_data["game_type_id"] = game_type_id

        # Validate content data
        try:
            validated_content = ContentModel(**content_data)
        except Exception as validation_error:
            return failResponse(
                STATUS_CODE.BAD_REQUEST,
                f"Validierungsfehler: {str(validation_error)}",  # Validation error: {str(validation_error)}
            )
        update_data = validated_content.to_dict()
        update_data["updated_at"] = datetime.utcnow()

        result = content_coll.update_one(
            {"_id": ObjectId(content_id)}, {"$set": update_data}
        )

        if result.matched_count == 0:
            return failResponse(
                STATUS_CODE.OK, "Spielinhalt nicht gefunden"
            )  # Game content not found

        content = content_coll.find_one({"_id": ObjectId(content_id)})
        return sucessResponse(
            STATUS_CODE.OK,
            "Spielinhalt erfolgreich aktualisiert",  # Game content updated successfully
            game_content_serializer(content),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.delete("/admin/game-content")
async def delete_game_content(
    content_id: str,
    game_type_id: Annotated[str, Body(embed=True)],
    admin_id: str = Depends(authenticate),
):
    try:
        # Get game type to find collection
        game_type = game_types_coll.find_one({"_id": ObjectId(game_type_id)})
        if not game_type:
            return failResponse(
                STATUS_CODE.OK, "Spieltyp nicht gefunden"
            )  # Game type not found

        content_coll = get_game_content_collection(game_type["collection_name"])
        result = content_coll.delete_one({"_id": ObjectId(content_id)})

        if result.deleted_count == 0:
            return failResponse(
                STATUS_CODE.OK, "Spielinhalt nicht gefunden"
            )  # Game content not found

        return simpleResponse(
            STATUS_CODE.OK, "Spielinhalt erfolgreich gelöscht"
        )  # Game content deleted successfully
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


# USER ENDPOINTS - Game System
@gaming_router.get("/user/stats")
async def get_user_stats(user_id: str = Depends(authenticate)):
    try:
        stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})
        if not stats:
            # Create initial stats for new user
            initial_stats = UserGameStatsModel(user_id=user_id)
            user_game_stats_coll.insert_one(initial_stats.to_dict())
            stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})

        return sucessResponse(
            STATUS_CODE.OK,
            "Benutzerstatistiken erfolgreich abgerufen",  # User stats fetched successfully
            user_game_stats_serializer(stats),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/game-types")
async def get_active_game_types(user_id: str = Depends(authenticate)):
    try:
        game_types = list(game_types_coll.find({"is_active": True}).sort("name", 1))

        return sucessResponse(
            STATUS_CODE.OK,
            "Aktive Spieltypen erfolgreich abgerufen",  # Active game types fetched successfully
            game_types_serializer(game_types),
        )
    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.post("/challenge-match")
async def challenge_match(
    opponent_id: Annotated[str, Body(embed=True)], user_id: str = Depends(authenticate)
):
    try:
        # First check if user has any existing sessions where they need to submit answers
        # existing_session = game_sessions_coll.find_one(
        #     {
        #         "$and": [
        #             {
        #                 "$or": [
        #                     {"player1_id": ObjectId(user_id)},
        #                     {"player2_id": ObjectId(user_id)},
        #                 ]
        #             },
        #             {
        #                 "$or": [
        #                     {
        #                         "$and": [
        #                             {"player1_id": ObjectId(user_id)},
        #                             {
        #                                 "$or": [
        #                                     {"player1_answers": {"$exists": False}},
        #                                     {"player1_answers": {}},
        #                                 ]
        #                             },
        #                         ]
        #                     },
        #                     {
        #                         "$and": [
        #                             {"player2_id": ObjectId(user_id)},
        #                             {
        #                                 "$or": [
        #                                     {"player2_answers": {"$exists": False}},
        #                                     {"player2_answers": {}},
        #                                 ]
        #                             },
        #                         ]
        #                     },
        #                 ]
        #             },
        #         ]
        #     }
        # )

        # if existing_session:
        #     return failResponse(
        #         STATUS_CODE.OK,
        #         "You have an existing game session where you need to submit answers",
        #         {},
        #     )

        # Check if opponent exists
        opponent = user_coll.find_one({"_id": ObjectId(opponent_id)})
        if not opponent:
            return failResponse(
                STATUS_CODE.OK, "Gegner nicht gefunden"
            )  # Opponent not found

        # Check if trying to challenge self
        if user_id == opponent_id:
            return failResponse(
                STATUS_CODE.OK, "Sie können sich nicht selbst herausfordern"
            )  # Cannot challenge yourself

        # Check if opponent has pending sessions
        # opponent_pending_session = game_sessions_coll.find_one(
        #     {
        #         "$and": [
        #             {
        #                 "$or": [
        #                     {"player1_id": ObjectId(opponent_id)},
        #                     {"player2_id": ObjectId(opponent_id)},
        #                 ]
        #             },
        #             {
        #                 "$or": [
        #                     {
        #                         "$and": [
        #                             {"player1_id": ObjectId(opponent_id)},
        #                             {
        #                                 "$or": [
        #                                     {"player1_answers": {"$exists": False}},
        #                                     {"player1_answers": {}},
        #                                 ]
        #                             },
        #                         ]
        #                     },
        #                     {
        #                         "$and": [
        #                             {"player2_id": ObjectId(opponent_id)},
        #                             {
        #                                 "$or": [
        #                                     {"player2_answers": {"$exists": False}},
        #                                     {"player2_answers": {}},
        #                                 ]
        #                             },
        #                         ]
        #                     },
        #                 ]
        #             },
        #         ]
        #     }
        # )

        # if opponent_pending_session:
        #     return failResponse(
        #         STATUS_CODE.OK,
        #         "Der Gegner hat eine ausstehende Spielsitzung und kann derzeit keine Herausforderungen annehmen",  # Opponent has a pending game session and cannot accept challenges right now
        #     )

        # Get user stats
        user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})
        if not user_stats:
            # Create initial stats
            initial_stats = UserGameStatsModel(user_id=user_id)
            user_game_stats_coll.insert_one(initial_stats.to_dict())
            user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})

        # Check if user has enough coins
        if user_stats["coins"] < GAME_COSTS["start_game"]:
            return failResponse(
                STATUS_CODE.OK,
                "Nicht genügend Münzen, um eine Herausforderung zu starten",  # Insufficient coins to start a challenge
            )

        # Check if there's already a pending challenge between these players
        existing_challenge = game_sessions_coll.find_one(
            {
                "$and": [
                    {"status": {"$ne": "completed"}},
                    {
                        "$or": [
                            {
                                "$and": [
                                    {"player1_id": ObjectId(user_id)},
                                    {"player2_id": ObjectId(opponent_id)},
                                ]
                            },
                            {
                                "$and": [
                                    {"player1_id": ObjectId(opponent_id)},
                                    {"player2_id": ObjectId(user_id)},
                                ]
                            },
                        ]
                    },
                ]
            }
        )

        if existing_challenge:
            return failResponse(
                STATUS_CODE.OK,
                "Es gibt bereits eine ausstehende Herausforderung zwischen Ihnen und diesem Spieler",  # There is already a pending challenge between you and this player
            )

        # Get active game types
        active_game_types = list(game_types_coll.find({"is_active": True}))
        if len(active_game_types) < 4:
            return failResponse(
                STATUS_CODE.OK,
                "Nicht genügend aktive Spieltypen verfügbar",  # Not enough active game types available
            )

        # Select 4 random game types
        selected_game_types = random.sample(active_game_types, 4)
        game_type_ids = [str(gt["_id"]) for gt in selected_game_types]

        # Deduct coins from challenger
        user_game_stats_coll.update_one(
            {"user_id": ObjectId(user_id)},
            {"$inc": {"coins": -GAME_COSTS["start_game"]}},
        )

        # Create challenge session
        session_data = GameSessionModel(
            player1_id=user_id,
            player2_id=opponent_id,  # Set opponent as player2
            game_types=game_type_ids,
            coins_bet=GAME_COSTS["start_game"],
            status="waiting",  # Remains waiting until games are finalized
        )

        result = game_sessions_coll.insert_one(session_data.to_dict())
        session = game_sessions_coll.find_one({"_id": result.inserted_id})

        return sucessResponse(
            STATUS_CODE.OK,
            "Herausforderung erfolgreich erstellt",  # Challenge created successfully
            {
                "session": game_session_serializer(session),
            },
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.post("/start-random-match")
async def start_random_match(user_id: str = Depends(authenticate)):
    try:
        # First check if user has any existing sessions where they need to submit answers
        existing_session = game_sessions_coll.count_documents(
            {
                "$and": [
                    {
                        "$or": [
                            {"player1_id": ObjectId(user_id)},
                            {"player2_id": ObjectId(user_id)},
                        ]
                    },
                    {
                        "$or": [
                            {
                                "$and": [
                                    {"player1_id": ObjectId(user_id)},
                                    {
                                        "$or": [
                                            {"player1_answers": {"$exists": False}},
                                            {"player1_answers": {}},
                                        ]
                                    },
                                ]
                            },
                            {
                                "$and": [
                                    {"player2_id": ObjectId(user_id)},
                                    {
                                        "$or": [
                                            {"player2_answers": {"$exists": False}},
                                            {"player2_answers": {}},
                                        ]
                                    },
                                ]
                            },
                        ]
                    },
                ]
            }
        )

        if existing_session > 2:
            return failResponse(
                STATUS_CODE.OK,
                "Du hast mehr als 3 laufende Spiele. Beende eines davon, um ein neues zu starten.",
                # "You have more then 3 pending match. Complete one of them to start a new one",
                {},
            )
        # Get user stats
        user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})
        if not user_stats:
            # Create initial stats
            initial_stats = UserGameStatsModel(user_id=user_id)
            user_game_stats_coll.insert_one(initial_stats.to_dict())
            user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})

        # Check if user has enough coins
        if user_stats["coins"] < GAME_COSTS["start_game"]:
            return failResponse(
                STATUS_CODE.OK, "Nicht genügend Münzen, um ein Spiel zu starten"
            )  # Insufficient coins to start a game

        # Check for existing waiting games
        waiting_session = game_sessions_coll.find_one(
            {
                "status": "waiting",
                "player1_id": {"$ne": ObjectId(user_id)},
                "game_contents": {
                    "$exists": True,
                    "$ne": [],
                },  # Only join games with finalized content
            }
        )

        if waiting_session:
            # Join existing game
            game_sessions_coll.update_one(
                {"_id": waiting_session["_id"]},
                {
                    "$set": {
                        "player2_id": ObjectId(user_id),
                        "status": "in_progress",
                        "updated_at": datetime.utcnow(),
                    }
                },
            )

            # Deduct coins from both players
            user_game_stats_coll.update_one(
                {"user_id": ObjectId(user_id)},
                {"$inc": {"coins": -GAME_COSTS["start_game"]}},
            )

            session = game_sessions_coll.find_one({"_id": waiting_session["_id"]})
            return sucessResponse(
                STATUS_CODE.OK,
                "Bestehender Spielsitzung beigetreten",  # Joined existing game session
                {
                    "session": game_session_serializer(session),
                },
            )
        else:
            # Create new game session with random games
            active_game_types = list(game_types_coll.find({"is_active": True}))
            if len(active_game_types) < 4:
                return failResponse(
                    STATUS_CODE.OK,
                    "Nicht genügend aktive Spieltypen verfügbar",  # Not enough active game types available
                )

            # Select 4 random game types
            selected_game_types = random.sample(active_game_types, 4)
            game_type_ids = [str(gt["_id"]) for gt in selected_game_types]

            # Deduct coins
            user_game_stats_coll.update_one(
                {"user_id": ObjectId(user_id)},
                {"$inc": {"coins": -GAME_COSTS["start_game"]}},
            )

            # Create session
            session_data = GameSessionModel(
                player1_id=user_id,
                game_types=game_type_ids,
                coins_bet=GAME_COSTS["start_game"],
            )

            result = game_sessions_coll.insert_one(session_data.to_dict())
            session = game_sessions_coll.find_one({"_id": result.inserted_id})

            return sucessResponse(
                STATUS_CODE.OK,
                "Neue Spielsitzung erstellt",  # New game session created
                {
                    "session": game_session_serializer(session),
                    "selected_games": game_types_serializer(selected_game_types),
                },
            )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.post("/shuffle-games")
async def shuffle_games(
    session_id: Annotated[str, Body(embed=True)], user_id: str = Depends(authenticate)
):
    try:
        # Get session
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return failResponse(
                STATUS_CODE.OK, "Spielsitzung nicht gefunden"
            )  # Game session not found

        # Check if user is player1 and session is waiting
        if str(session["player1_id"]) != user_id or session["status"] != "waiting":
            return failResponse(
                STATUS_CODE.OK, "Sie können die Spiele für diese Sitzung nicht mischen"
            )  # Cannot shuffle games for this session

        # Check coins
        user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})
        if user_stats["coins"] < GAME_COSTS["shuffle_deck"]:
            return failResponse(
                STATUS_CODE.OK, "Nicht genügend Münzen, um die Spiele zu mischen"
            )  # Insufficient coins to shuffle games

        # Get new random games
        active_game_types = list(game_types_coll.find({"is_active": True}))
        if len(active_game_types) < 4:
            return failResponse(
                STATUS_CODE.OK,
                "Nicht genügend aktive Spieltypen verfügbar",  # Not enough active game types available
            )

        selected_game_types = random.sample(active_game_types, 4)
        game_type_ids = [ObjectId(gt["_id"]) for gt in selected_game_types]

        # Update session and deduct coins
        game_sessions_coll.update_one(
            {"_id": ObjectId(session_id)},
            {"$set": {"game_types": game_type_ids, "updated_at": datetime.utcnow()}},
        )

        user_game_stats_coll.update_one(
            {"user_id": ObjectId(user_id)},
            {"$inc": {"coins": -GAME_COSTS["shuffle_deck"]}},
        )

        return sucessResponse(
            STATUS_CODE.OK,
            "Spiele erfolgreich gemischt",  # Games shuffled successfully
            {
                "selected_games": game_types_serializer(selected_game_types),
                "coins_deducted": GAME_COSTS["shuffle_deck"],
            },
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/session/{session_id}/games")
async def get_session_games(session_id: str, user_id: str = Depends(authenticate)):
    try:
        # Get session
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return failResponse(
                STATUS_CODE.OK, "Spielsitzung nicht gefunden"
            )  # Game session not found

        # Check if user is part of this session
        if str(session["player1_id"]) != user_id and (
            not session.get("player2_id") or str(session["player2_id"]) != user_id
        ):
            return failResponse(
                STATUS_CODE.OK, "Sie sind nicht Teil dieser Spielsitzung"
            )  # You are not part of this game session

        # Get game type details
        game_types = []
        for game_type_id in session.get("game_types", []):
            game_type = game_types_coll.find_one({"_id": game_type_id})
            if game_type:
                game_types.append(game_type)

        return sucessResponse(
            STATUS_CODE.OK,
            "Spiele der Sitzung erfolgreich abgerufen",  # Session games fetched successfully
            {
                "session_id": session_id,
                "status": session["status"],
                "selected_games": game_types_serializer(game_types),
                "games_finalized": len(session.get("game_contents", [])) > 0,
                "total_games": len(session.get("game_types", [])),
            },
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.post("/replace-game")
async def replace_specific_game(
    session_id: Annotated[str, Body(embed=True)],
    old_game_type_id: Annotated[str, Body(embed=True)],
    user_id: str = Depends(authenticate),
):
    try:
        # Get session
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return failResponse(
                STATUS_CODE.OK, "Spielsitzung nicht gefunden"
            )  # Game session not found

        # Check if user is player1 and session is waiting
        if str(session["player1_id"]) != user_id or session["status"] != "waiting":
            return failResponse(
                STATUS_CODE.OK, "Sie können das Spiel für diese Sitzung nicht ersetzen"
            )  # Cannot replace game for this session

        # Check coins
        user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})
        if user_stats["coins"] < GAME_COSTS["replace_game"]:
            return failResponse(
                STATUS_CODE.OK, "Nicht genügend Münzen, um das Spiel zu ersetzen"
            )  # Insufficient coins to replace game

        # Check if old game is in session
        old_game_id = ObjectId(old_game_type_id)
        if old_game_id not in session["game_types"]:
            return failResponse(
                STATUS_CODE.OK,
                "Spieltyp nicht in der aktuellen Sitzung gefunden",  # Game type not found in current session
            )

        # Get available games (excluding current ones)
        current_game_ids = session["game_types"]
        available_games = list(
            game_types_coll.find({"is_active": True, "_id": {"$nin": current_game_ids}})
        )

        if not available_games:
            return failResponse(
                STATUS_CODE.OK,
                "Keine weiteren Spiele zum Ersetzen verfügbar",  # No other games available to replace with
            )

        # Select random replacement
        new_game = random.choice(available_games)

        # Replace the game
        updated_game_types = [
            ObjectId(new_game["_id"]) if gt_id == old_game_id else gt_id
            for gt_id in session["game_types"]
        ]

        game_sessions_coll.update_one(
            {"_id": ObjectId(session_id)},
            {
                "$set": {
                    "game_types": updated_game_types,
                    "updated_at": datetime.utcnow(),
                }
            },
        )

        user_game_stats_coll.update_one(
            {"user_id": ObjectId(user_id)},
            {"$inc": {"coins": -GAME_COSTS["replace_game"]}},
        )

        return sucessResponse(
            STATUS_CODE.OK,
            "Spiel erfolgreich ersetzt",  # Game replaced successfully
            {
                "replaced_game": game_type_serializer(new_game),
                "coins_deducted": GAME_COSTS["replace_game"],
            },
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.post("/finalize-games")
async def finalize_games(
    session_id: Annotated[str, Body(embed=True)], user_id: str = Depends(authenticate)
):
    try:
        # Get session
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return failResponse(
                STATUS_CODE.OK, "Spielsitzung nicht gefunden"
            )  # Game session not found

        # Check if user is player1 and session is waiting
        if str(session["player1_id"]) != user_id or (
            session["status"] != "waiting" and session["player2_id"] is None
        ):
            return failResponse(
                STATUS_CODE.OK,
                "Sie können die Spiele für diese Sitzung nicht finalisieren",  # Cannot finalize games for this session
            )

        # Get user rank for content selection
        user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})
        user_rank = user_stats["current_rank"]

        # Select one content for each game type based on user rank
        selected_contents = []
        for game_type_id in session["game_types"]:
            # Get game type info
            game_type = game_types_coll.find_one({"_id": game_type_id})
            if not game_type:
                continue

            content_coll = get_game_content_collection(game_type["collection_name"])

            # Get all available content for this game type and rank
            cursor = content_coll.aggregate(
                [
                    {"$match": {"rank": user_rank}},
                    {"$sample": {"size": 1}},
                ]
            )
            available_contents = next(cursor, None)

            if not available_contents:
                # Fallback to Anfänger if no content for user's rank
                available_contents = content_coll.aggregate(
                    {"$match": {"game_type_id": game_type_id, "rank": "Anfänger"}},
                    {"$sample": {"size": 1}},
                ).next()

            if available_contents:

                selected_contents.append(
                    {
                        "id": available_contents["_id"],
                        "game_id": game_type["_id"],
                    }
                )

        if len(selected_contents) != 4:
            return failResponse(
                STATUS_CODE.OK,
                "Für alle ausgewählten Spiele konnte kein Inhalt gefunden werden",  # Could not find content for all selected games
            )

        # Update session with selected content

        updatefields = {
            "game_contents": selected_contents,
            "updated_at": datetime.utcnow(),
        }
        if session["player2_id"] is not None:
            updatefields["status"] = "in_progress"
        game_sessions_coll.update_one(
            {"_id": ObjectId(session_id)},
            {"$set": updatefields},
        )

        return sucessResponse(
            STATUS_CODE.OK,
            "Spiele erfolgreich finalisiert. Warten auf den Gegner zum Beitreten.",  # Games finalized successfully. Waiting for opponent to join.
            {"content_count": len(selected_contents)},
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/session/{session_id}/content")
async def get_session_content(session_id: str, user_id: str = Depends(authenticate)):
    try:
        # Get session
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return failResponse(
                STATUS_CODE.OK, "Spielsitzung nicht gefunden"
            )  # Game session not found

        # Check if user is part of this session
        if str(session["player1_id"]) != user_id and (
            not session.get("player2_id") or str(session["player2_id"]) != user_id
        ):
            return failResponse(
                STATUS_CODE.OK, "Sie sind nicht Teil dieser Spielsitzung"
            )  # You are not part of this game session

        # Get content details
        contents = []
        for contentObject in session.get("game_contents", []):
            # Find which collection this content belongs to
            game_type = game_types_coll.find_one({"_id": contentObject["game_id"]})

            content_coll = get_game_content_collection(game_type.get("collection_name"))

            cursor = content_coll.aggregate(
                [
                    {"$match": {"_id": contentObject["id"]}},  # filter first
                    {"$sample": {"size": 1}},  # then randomize
                ]
            )
            content = next(cursor, None)
            if content:
                content["game_name"] = game_type.get("name")
                content["game_image"] = game_type.get("image")
                content["game_title"] = game_type.get("game_title")

                content_data = game_content_serializer(content)
                content_data.pop("correct_answer", None)
                contents.append(content_data)

        return sucessResponse(
            STATUS_CODE.OK,
            "Sitzungsinhalt erfolgreich abgerufen",  # Session content fetched successfully
            {"session": game_session_serializer(session), "contents": contents},
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.post("/submit-answers")
async def submit_answers(
    session_id: Annotated[str, Body(embed=True)],
    answers: Annotated[dict, Body(embed=True)],  # {content_id: answer}
    user_id: str = Depends(authenticate),
):
    try:
        # Get session
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return failResponse(
                STATUS_CODE.OK, "Spielsitzung nicht gefunden"
            )  # Game session not found

        # Check if user is part of this session
        is_player1 = str(session["player1_id"]) == user_id
        is_player2 = session.get("player2_id") and str(session["player2_id"]) == user_id

        if not (is_player1 or is_player2):
            return failResponse(
                STATUS_CODE.OK, "Sie sind nicht Teil dieser Spielsitzung"
            )  # You are not part of this game session

        # Update answers
        if is_player1:
            update_field = "player1_answers"
        else:
            update_field = "player2_answers"

        game_sessions_coll.update_one(
            {"_id": ObjectId(session_id)},
            {"$set": {update_field: answers, "updated_at": datetime.utcnow()}},
        )

        # Check if both players have submitted answers
        updated_session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})

        if (
            updated_session.get("player1_answers")
            and updated_session.get("player2_answers")
            and updated_session["status"] == "in_progress"
        ):
            await calculate_game_results(session_id)

        return sucessResponse(
            STATUS_CODE.OK, "Antworten erfolgreich übermittelt", {}
        )  # Answers submitted successfully

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/test/{session_id}")
async def submit_answers(
    session_id: str,
):
    try:
        await calculate_game_results(session_id)

        return sucessResponse(
            STATUS_CODE.OK, "Antworten erfolgreich übermittelt", {}
        )  # Answers submitted successfully

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


async def calculate_game_results(session_id: str):
    """Calculate game results and update user stats"""
    try:
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return

        # Get correct answers
        player1_score = 0
        player2_score = 0
        for contentObject in session.get("game_contents", []):
            # Find which collection this content belongs to
            found_content = None
            game_type = game_types_coll.find_one({"_id": contentObject["game_id"]})

            content_coll = get_game_content_collection(game_type.get("collection_name"))

            content = content_coll.find_one(
                {"_id": contentObject["id"]}  # filter first
            )
            found_content = content

            if found_content:
                correct_answer = found_content["correct_answer"]
                content_id_str = str(found_content["_id"])

                # Check player1 answer
                if (
                    session.get("player1_answers", {}).get(content_id_str)
                    == correct_answer
                ):
                    player1_score += 1

                # Check player2 answer
                if (
                    session.get("player2_answers", {}).get(content_id_str)
                    == correct_answer
                ):
                    player2_score += 1
        print(player1_score)
        print(player2_score)
        # Determine winner
        winner_id = None
        if player1_score > player2_score:
            winner_id = session["player1_id"]
            result1, result2 = "win", "loss"
        elif player2_score > player1_score:
            winner_id = session["player2_id"]
            result1, result2 = "loss", "win"
        else:
            result1, result2 = "draw", "draw"

        # Get user stats
        player1_stats = user_game_stats_coll.find_one(
            {"user_id": session["player1_id"]}
        )
        player2_stats = user_game_stats_coll.find_one(
            {"user_id": session["player2_id"]}
        )

        # Calculate points changes
        player1_points_change = calculate_points_change(
            player1_stats["current_rank"], result1
        )
        player2_points_change = calculate_points_change(
            player2_stats["current_rank"], result2
        )

        # Update points
        new_player1_points = max(
            0, player1_stats["total_points"] + player1_points_change
        )
        new_player2_points = max(
            0, player2_stats["total_points"] + player2_points_change
        )

        # Calculate new ranks
        player1_old_rank = player1_stats["current_rank"]
        player2_old_rank = player2_stats["current_rank"]
        player1_new_rank = get_rank_from_points(new_player1_points)
        player2_new_rank = get_rank_from_points(new_player2_points)

        # Calculate coin rewards for ranking up
        player1_coins_change = 0
        player2_coins_change = 0

        if player1_new_rank != player1_old_rank and RANKS.index(
            player1_new_rank
        ) > RANKS.index(player1_old_rank):
            player1_coins_change = get_rank_up_reward(player1_new_rank)

        if player2_new_rank != player2_old_rank and RANKS.index(
            player2_new_rank
        ) > RANKS.index(player2_old_rank):
            player2_coins_change = get_rank_up_reward(player2_new_rank)

        # Update user stats
        user_game_stats_coll.update_one(
            {"user_id": session["player1_id"]},
            {
                "$set": {
                    "current_rank": player1_new_rank,
                    "total_points": new_player1_points,
                    "updated_at": datetime.utcnow(),
                },
                "$inc": {
                    "games_played": 1,
                    "games_won": 1 if result1 == "win" else 0,
                    "games_lost": 1 if result1 == "loss" else 0,
                    "games_drawn": 1 if result1 == "draw" else 0,
                    "coins": player1_coins_change,
                },
            },
        )

        user_game_stats_coll.update_one(
            {"user_id": session["player2_id"]},
            {
                "$set": {
                    "current_rank": player2_new_rank,
                    "total_points": new_player2_points,
                    "updated_at": datetime.utcnow(),
                },
                "$inc": {
                    "games_played": 1,
                    "games_won": 1 if result2 == "win" else 0,
                    "games_lost": 1 if result2 == "loss" else 0,
                    "games_drawn": 1 if result2 == "draw" else 0,
                    "coins": player2_coins_change,
                },
            },
        )

        # Update session
        game_sessions_coll.update_one(
            {"_id": ObjectId(session_id)},
            {
                "$set": {
                    "player1_score": player1_score,
                    "player2_score": player2_score,
                    "winner_id": winner_id,
                    "status": "completed",
                    "updated_at": datetime.utcnow(),
                }
            },
        )

        # Create game result record
        result_data = GameResultModel(
            session_id=session_id,
            player1_id=str(session["player1_id"]),
            player2_id=str(session["player2_id"]),
            winner_id=str(winner_id) if winner_id else None,
            player1_points_change=player1_points_change,
            player2_points_change=player2_points_change,
            player1_coins_change=player1_coins_change,
            player2_coins_change=player2_coins_change,
            player1_rank_before=player1_old_rank,
            player2_rank_before=player2_old_rank,
            player1_rank_after=player1_new_rank,
            player2_rank_after=player2_new_rank,
        )

        game_results_coll.insert_one(result_data.to_dict())

    except Exception as e:
        print(f"Error calculating game results: {str(e)}")


@gaming_router.get("/session/{session_id}/results")
async def get_session_results(session_id: str, user_id: str = Depends(authenticate)):
    try:
        # Get session
        session = game_sessions_coll.find_one({"_id": ObjectId(session_id)})
        if not session:
            return failResponse(
                STATUS_CODE.OK, "Spielsitzung nicht gefunden"
            )  # Game session not found

        # Check if user is part of this session
        if str(session["player1_id"]) != user_id and (
            not session.get("player2_id") or str(session["player2_id"]) != user_id
        ):
            return failResponse(
                STATUS_CODE.OK, "Sie sind nicht Teil dieser Spielsitzung"
            )  # You are not part of this game session

        question_results = []
        player1_correct = 0
        player2_correct = 0

        for contentObject in session.get("game_contents", []):
            # Find which collection this content belongs to
            found_content = None
            game_type = game_types_coll.find_one({"_id": contentObject["game_id"]})

            content_coll = get_game_content_collection(game_type.get("collection_name"))

            content = content_coll.find_one(
                {"_id": contentObject["id"]}  # filter first
            )
            found_content = content

            if found_content:
                correct_answer = found_content["correct_answer"]
                content_id_str = str(found_content["_id"])
                # Get player answers
                player1_answer = session.get("player1_answers", {}).get(content_id_str)
                player2_answer = session.get("player2_answers", {}).get(content_id_str)

                # Check if answers are correct
                player1_is_correct = player1_answer == correct_answer
                player2_is_correct = player2_answer == correct_answer

                if player1_is_correct:
                    player1_correct += 1
                if player2_is_correct:
                    player2_correct += 1

                # Prepare question result
                question_result = {
                    "question_id": content_id_str,
                    "anime": found_content.get("anime"),
                    "question": found_content.get("question"),
                    "options": {
                        "A": found_content.get("option_a"),
                        "B": found_content.get("option_b"),
                        "C": found_content.get("option_c"),
                        "D": found_content.get("option_d"),
                    },
                    "correct_answer": correct_answer,
                    "player1_answer": player1_answer,
                    "player2_answer": player2_answer,
                    "player1_is_correct": player1_is_correct,
                    "player2_is_correct": player2_is_correct,
                }

                # Add picture_url if it exists (for Silhouette games)
                if "picture_url" in found_content:
                    question_result["picture_url"] = found_content["picture_url"]

                question_results.append(question_result)

        # for content_id in session.get("game_contents", []):
        #     # Find the content in appropriate collection
        #     found_content = None
        #     game_types = list(game_types_coll.find({"is_active": True}))

        #     for game_type in game_types:
        #         content_coll = get_game_content_collection(game_type["collection_name"])
        #         content = content_coll.find_one({"_id": content_id})
        #         if content:
        #             found_content = content
        #             break

        #     if not found_content:
        #         continue

        # Get player information
        player1 = user_coll.find_one({"_id": session["player1_id"]})
        player2 = (
            user_coll.find_one({"_id": session["player2_id"]})
            if session.get("player2_id")
            else None
        )

        # Get game result record for points/coins changes
        game_result = game_results_coll.find_one({"session_id": ObjectId(session_id)})

        # Determine current user's perspective
        is_current_user_player1 = str(session["player1_id"]) == user_id
        current_user_score = (
            player1_correct if is_current_user_player1 else player2_correct
        )
        opponent_score = player2_correct if is_current_user_player1 else player1_correct

        # Determine result for current user
        if current_user_score > opponent_score:
            user_result = "win"
        elif current_user_score < opponent_score:
            user_result = "loss"
        else:
            user_result = "draw"

        response_data = {
            "session_id": session_id,
            "session_status": session["status"],
            "total_questions": len(question_results),
            "user_result": user_result,
            "scores": {
                "your_score": current_user_score,
                "opponent_score": opponent_score,
                "your_correct_answers": current_user_score,
                "opponent_correct_answers": opponent_score,
            },
            "players": {
                "player1": user_serializer(player1) if player1 else None,
                "player2": user_serializer(player2) if player2 else None,
                "you_are_player1": is_current_user_player1,
            },
            "questions": question_results,
        }

        # Add points/coins changes if available
        if game_result:
            if is_current_user_player1:
                response_data["points_change"] = game_result.get(
                    "player1_points_change", 0
                )
                response_data["coins_change"] = game_result.get(
                    "player1_coins_change", 0
                )
                response_data["rank_before"] = game_result.get("player1_rank_before")
                response_data["rank_after"] = game_result.get("player1_rank_after")
            else:
                response_data["points_change"] = game_result.get(
                    "player2_points_change", 0
                )
                response_data["coins_change"] = game_result.get(
                    "player2_coins_change", 0
                )
                response_data["rank_before"] = game_result.get("player2_rank_before")
                response_data["rank_after"] = game_result.get("player2_rank_after")

        return sucessResponse(
            STATUS_CODE.OK,
            "Sitzungsergebnisse erfolgreich abgerufen",
            response_data,  # Session results fetched successfully
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/user/ongoing-games")
async def get_ongoing_games(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        # Get games where user is involved and status is not completed
        pipeline = [
            {
                "$match": {
                    "$and": [
                        {
                            "$or": [
                                {"player1_id": ObjectId(user_id)},
                                {"player2_id": ObjectId(user_id)},
                            ]
                        },
                        {"status": {"$in": ["waiting", "in_progress"]}},
                    ]
                }
            },
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
        ]

        sessions = list(game_sessions_coll.aggregate(pipeline))

        return sucessResponse(
            STATUS_CODE.OK,
            "Laufende Spiele erfolgreich abgerufen",  # Ongoing games fetched successfully
            game_sessions_serializer(sessions),
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/user/completed-games")
async def get_completed_games(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
    user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        # Get completed games with results
        pipeline = [
            {
                "$match": {
                    "$or": [
                        {"player1_id": ObjectId(user_id)},
                        {"player2_id": ObjectId(user_id)},
                    ]
                }
            },
            {
                "$lookup": {
                    "from": "game_sessions",
                    "localField": "session_id",
                    "foreignField": "_id",
                    "as": "session",
                }
            },
            {"$unwind": "$session"},
            {"$match": {"session.status": "completed"}},
            {
                "$lookup": {
                    "from": "users",
                    "localField": "player1_id",
                    "foreignField": "_id",
                    "as": "player1",
                }
            },
            {
                "$lookup": {
                    "from": "users",
                    "localField": "player2_id",
                    "foreignField": "_id",
                    "as": "player2",
                }
            },
            {"$unwind": "$player1"},
            {"$unwind": "$player2"},
            {"$sort": {"created_at": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
        ]

        results = list(game_results_coll.aggregate(pipeline))

        # Serialize results with user info
        serialized_results = []
        for result in results:
            result_data = game_result_serializer(result)
            result_data["player1"] = user_serializer(result["player1"])
            result_data["player2"] = user_serializer(result["player2"])
            result_data["session"] = game_session_serializer(result["session"])
            serialized_results.append(result_data)

        return sucessResponse(
            STATUS_CODE.OK,
            "Abgeschlossene Spiele erfolgreich abgerufen",
            serialized_results,  # Completed games fetched successfully
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/leaderboard")
async def get_leaderboard(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user_id: str = Depends(authenticate),
):
    try:
        skip = (page - 1) * limit

        # Get top players by points
        pipeline = [
            {
                "$lookup": {
                    "from": "users",
                    "localField": "user_id",
                    "foreignField": "_id",
                    "as": "user",
                }
            },
            {"$unwind": "$user"},
            {"$sort": {"total_points": DESCENDING}},
            {"$skip": skip},
            {"$limit": limit},
        ]

        leaderboard = list(user_game_stats_coll.aggregate(pipeline))

        # Serialize with user info
        serialized_leaderboard = []
        for i, entry in enumerate(leaderboard):
            stats_data = user_game_stats_serializer(entry)
            stats_data["user"] = user_serializer(entry["user"])
            stats_data["rank_position"] = skip + i + 1
            serialized_leaderboard.append(stats_data)

        return sucessResponse(
            STATUS_CODE.OK,
            "Bestenliste erfolgreich abgerufen",
            serialized_leaderboard,  # Leaderboard fetched successfully
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))


@gaming_router.get("/get-free-coins")
async def get_free_coins(user_id: str = Depends(authenticate)):
    try:
        # Get current date (without time)
        current_date = datetime.utcnow().date()

        # Check if user already claimed coins today
        existing_claim = daily_coins_claims_coll.find_one(
            {
                "user_id": ObjectId(user_id),
                "claim_date": {
                    "$gte": datetime.combine(current_date, datetime.min.time()),
                    "$lt": datetime.combine(current_date, datetime.max.time()),
                },
            }
        )

        if existing_claim:
            return failResponse(
                STATUS_CODE.OK,
                "Sie haben Ihre kostenlosen Münzen für heute bereits abgeholt. Kommen Sie morgen wieder!",  # You have already claimed your free coins for today. Come back tomorrow!
            )

        # Get or create user game stats
        user_stats = user_game_stats_coll.find_one({"user_id": ObjectId(user_id)})
        if not user_stats:
            # Create new stats for user
            new_stats = UserGameStatsModel(user_id=user_id)
            user_game_stats_coll.insert_one(new_stats.to_dict())
            current_coins = 100  # Starting coins
        else:
            current_coins = user_stats.get("coins", 0)

        # Add daily free coins
        new_balance = current_coins + DAILY_FREE_COINS

        # Update user's coin balance
        user_game_stats_coll.update_one(
            {"user_id": ObjectId(user_id)},
            {"$set": {"coins": new_balance, "updated_at": datetime.utcnow()}},
            upsert=True,
        )

        # Record the claim
        claim_record = DailyCoinsClaimModel(
            user_id=user_id,
            claim_date=datetime.combine(current_date, datetime.min.time()),
            coins_claimed=DAILY_FREE_COINS,
        )
        daily_coins_claims_coll.insert_one(claim_record.to_dict())

        # Calculate next claim date
        next_claim_date = current_date + timedelta(days=1)

        return sucessResponse(
            STATUS_CODE.OK,
            f"Sie haben {DAILY_FREE_COINS} kostenlose Münzen erhalten!",  # You received {DAILY_FREE_COINS} free coins!
            {
                "coins_received": DAILY_FREE_COINS,
                "new_balance": new_balance,
                "next_claim_available": next_claim_date.strftime("%Y-%m-%d"),
                "message": "Kommen Sie morgen wieder, um weitere kostenlose Münzen zu erhalten!",  # Come back tomorrow for more free coins!
            },
        )

    except Exception as e:
        return failResponse(STATUS_CODE.SERVER_ERROR, str(e))
