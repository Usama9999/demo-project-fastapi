from datetime import datetime
from typing import Literal, Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict, Field, validator
from bson import ObjectId
from enum import Enum


DAILY_FREE_COINS = 4
# Rank definitions
RANKS = ["Anfänger", "Bronze", "Silber", "Gold", "Platin", "Diamant", "Legende"]


# Point ranges for each rank
RANK_POINT_RANGES = {
    "Anfänger": (0, 999),
    "Bronze": (1000, 1199),
    "Silber": (1200, 1499),
    "Gold": (1500, 1799),
    "Platin": (1800, 2099),
    "Diamant": (2100, 2499),
    "Legende": (2500, float("inf")),
}

# Points gained/lost based on rank and result
RANK_POINTS = {
    "Anfänger": {"win": 5, "draw": 2, "loss": 0},
    "Bronze": {"win": 10, "draw": 4, "loss": -2},
    "Silber": {"win": 15, "draw": 6, "loss": -5},
    "Gold": {"win": 20, "draw": 8, "loss": -10},
    "Platin": {"win": 25, "draw": 10, "loss": -15},
    "Diamant": {"win": 30, "draw": 12, "loss": -20},
    "Legende": {"win": 35, "draw": 14, "loss": -25},
}

# Coins reward for ranking up
RANK_UP_REWARDS = {
    "Bronze": 5,
    "Silber": 10,
    "Gold": 15,
    "Platin": 20,
    "Diamant": 30,
    "Legende": 50,
}

# Game costs
GAME_COSTS = {"start_game": 1, "shuffle_deck": 1, "replace_game": 2}


class RankType(str, Enum):
    ANFANGER = "Anfänger"
    BRONZE = "Bronze"
    SILBER = "Silber"
    GOLD = "Gold"
    PLATIN = "Platin"
    DIAMANT = "Diamant"
    LEGENDE = "Legende"


class GameTypeModel(BaseModel):
    name: str
    description: Optional[str] = None
    collection_name: Literal[
        "estimation_question_game",
        "normal_question_game",
        "guess_attack_game",
        "guess_quote_game",
        "silhouette_game",
        "emojis_game",
        "stimmen_game",
        "waffen_game",
        "augen_game",
        "kleidung_game",
        "landschaft_game",
    ]  # Dynamic collection name for this game type

    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        return self.model_dump()


# Base model for all game content
class BaseGameContentModel(BaseModel):
    game_type_id: str
    rank: RankType
    anime: str
    question: str
    option_a: str
    option_b: str
    option_c: str
    option_d: str
    correct_answer: Literal["option_a", "option_b", "option_c", "option_d"]
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["game_type_id"] = ObjectId(self.game_type_id)
        return data


# Quiz Game Content Model
class QuizGameContentModel(BaseGameContentModel):
    pass  # Uses base fields only


# Guess Quotes Game Content Model
class GuessQuotesGameContentModel(BaseGameContentModel):
    pass  # Uses base fields only


# Silhouette Game Content Model
class SilhouetteGameContentModel(BaseGameContentModel):
    picture_url: str  # Required for silhouette games


class EmojiGameContentModel(BaseGameContentModel):
    picture_url: str


class WaffenGameContentModel(BaseGameContentModel):
    picture_url: str


class LandschaftGameContentModel(BaseGameContentModel):
    picture_url: str
    orignal_picture_url: str


class kleidungGameContentModel(BaseGameContentModel):
    picture_url: str


class StimmenGameContentModel(BaseGameContentModel):
    audio_url: str


# Dynamic content creation based on game type
def get_game_content_model(game_collection_name: str):
    """Return appropriate content model based on game type"""
    models = {
        "estimation_question_game": QuizGameContentModel,
        "guess_quote_game": GuessQuotesGameContentModel,
        "silhouette_game": SilhouetteGameContentModel,
        "emojis_game": EmojiGameContentModel,
        "stimmen_game": StimmenGameContentModel,
        "waffen_game": WaffenGameContentModel,
        "kleidung_game": kleidungGameContentModel,
        "landschaft_game": LandschaftGameContentModel,
    }
    return models.get(game_collection_name, BaseGameContentModel)


class GameSessionModel(BaseModel):
    player1_id: str
    player2_id: Optional[str] = None
    game_types: List[str]  # List of 4 game type IDs
    game_contents: List[str] = []  # List of selected game content IDs
    player1_answers: Dict[str, str] = {}  # game_content_id -> answer
    player2_answers: Dict[str, str] = {}  # game_content_id -> answer
    player1_score: int = 0
    player2_score: int = 0
    status: Literal["waiting", "in_progress", "completed"] = "waiting"
    winner_id: Optional[str] = None
    coins_bet: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["player1_id"] = ObjectId(self.player1_id)
        if self.player2_id:
            data["player2_id"] = ObjectId(self.player2_id)
        data["game_types"] = [ObjectId(gt_id) for gt_id in self.game_types]
        data["game_contents"] = [ObjectId(gc_id) for gc_id in self.game_contents]
        if self.winner_id:
            data["winner_id"] = ObjectId(self.winner_id)
        return data


class UserGameStatsModel(BaseModel):
    user_id: str
    current_rank: RankType = RankType.ANFANGER
    total_points: int = 0
    coins: int = 100  # Starting coins
    games_played: int = 0
    games_won: int = 0
    games_lost: int = 0
    games_drawn: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["user_id"] = ObjectId(self.user_id)
        return data


class GameResultModel(BaseModel):
    session_id: str
    player1_id: str
    player2_id: str
    winner_id: Optional[str] = None
    player1_points_change: int = 0
    player2_points_change: int = 0
    player1_coins_change: int = 0
    player2_coins_change: int = 0
    player1_rank_before: RankType
    player2_rank_before: RankType
    player1_rank_after: RankType
    player2_rank_after: RankType
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["session_id"] = ObjectId(self.session_id)
        data["player1_id"] = ObjectId(self.player1_id)
        data["player2_id"] = ObjectId(self.player2_id)
        if self.winner_id:
            data["winner_id"] = ObjectId(self.winner_id)
        return data


class DailyCoinsClaimModel(BaseModel):
    user_id: str
    claim_date: datetime  # Date when coins were claimed (date only, no time)
    coins_claimed: int
    created_at: datetime = Field(default_factory=datetime.utcnow)

    def to_dict(self):
        data = self.model_dump()
        data["user_id"] = ObjectId(self.user_id)
        return data

    def to_dict(self):
        data = self.model_dump()
        data["user_id"] = ObjectId(self.user_id)
        return data


# Helper functions
def get_rank_from_points(points: int) -> str:
    for rank, (min_points, max_points) in RANK_POINT_RANGES.items():
        if min_points <= points <= max_points:
            return rank
    return "Legende"  # Fallback for very high points


def calculate_points_change(player_rank: str, result: str) -> int:
    """Calculate points change based on rank and result (win/draw/loss)"""
    return RANK_POINTS.get(player_rank, {}).get(result, 0)


def get_rank_up_reward(new_rank: str) -> int:
    """Get coin reward for ranking up"""
    return RANK_UP_REWARDS.get(new_rank, 0)


# Serializer functions
def game_type_serializer(game_type) -> dict:
    if not game_type:
        return {}
    return {
        "id": str(game_type["_id"]),
        "name": game_type["name"],
        "description": game_type.get("description"),
        "image": game_type.get("image"),
        "collection_name": game_type.get("collection_name"),
        "is_active": game_type.get("is_active", True),
        "created_at": (
            game_type["created_at"].isoformat() if game_type.get("created_at") else None
        ),
        "updated_at": (
            game_type["updated_at"].isoformat() if game_type.get("updated_at") else None
        ),
    }


def game_types_serializer(game_types) -> list:
    return [game_type_serializer(gt) for gt in game_types]


def game_content_serializer(content) -> dict:
    if not content:
        return {}
    base_data = {
        "id": str(content["_id"]),
        "game_type_id": str(content["game_type_id"]),
        "rank": content["rank"],
        "anime": content["anime"],
        "game_name": content.get("game_name"),
        "game_image": content.get("game_image"),
        "game_title": content.get("game_title"),
        "question": content["question"],
        "option_a": content["option_a"],
        "option_b": content["option_b"],
        "option_c": content["option_c"],
        "option_d": content["option_d"],
        "correct_answer": content["correct_answer"],
        "created_at": (
            content["created_at"].isoformat() if content.get("created_at") else None
        ),
    }

    # Add optional fields if they exist
    if "picture_url" in content:
        base_data["picture_url"] = content["picture_url"]
    if "audio_url" in content:
        base_data["audio_url"] = content["audio_url"]

    return base_data


def game_contents_serializer(contents) -> list:
    return [game_content_serializer(content) for content in contents]


def game_session_serializer(session) -> dict:
    if not session:
        return {}
    return {
        "id": str(session["_id"]),
        "player1_id": str(session["player1_id"]),
        "player2_id": str(session["player2_id"]) if session.get("player2_id") else None,
        "game_types": [str(gt_id) for gt_id in session.get("game_types", [])],
        "game_contents": [str(gc_id) for gc_id in session.get("game_contents", [])],
        "player1_answers": session.get("player1_answers", {}),
        "player2_answers": session.get("player2_answers", {}),
        "player1_score": session.get("player1_score", 0),
        "player2_score": session.get("player2_score", 0),
        "status": session["status"],
        "winner_id": str(session["winner_id"]) if session.get("winner_id") else None,
        "coins_bet": session.get("coins_bet", 1),
        "created_at": (
            session["created_at"].isoformat() if session.get("created_at") else None
        ),
        "updated_at": (
            session["updated_at"].isoformat() if session.get("updated_at") else None
        ),
    }


def game_sessions_serializer(sessions) -> list:
    return [game_session_serializer(session) for session in sessions]


def user_game_stats_serializer(stats) -> dict:
    if not stats:
        return {}
    return {
        "user_id": str(stats["user_id"]),
        "current_rank": stats["current_rank"],
        "total_points": stats["total_points"],
        "coins": stats["coins"],
        "games_played": stats["games_played"],
        "games_won": stats["games_won"],
        "games_lost": stats["games_lost"],
        "games_drawn": stats["games_drawn"],
        "win_rate": round(
            (stats["games_won"] / max(stats["games_played"], 1)) * 100, 2
        ),
        "created_at": (
            stats["created_at"].isoformat() if stats.get("created_at") else None
        ),
        "updated_at": (
            stats["updated_at"].isoformat() if stats.get("updated_at") else None
        ),
    }


def game_result_serializer(result) -> dict:
    if not result:
        return {}
    return {
        "id": str(result["_id"]),
        "session_id": str(result["session_id"]),
        "player1_id": str(result["player1_id"]),
        "player2_id": str(result["player2_id"]),
        "winner_id": str(result["winner_id"]) if result.get("winner_id") else None,
        "player1_points_change": result["player1_points_change"],
        "player2_points_change": result["player2_points_change"],
        "player1_coins_change": result["player1_coins_change"],
        "player2_coins_change": result["player2_coins_change"],
        "player1_rank_before": result["player1_rank_before"],
        "player2_rank_before": result["player2_rank_before"],
        "player1_rank_after": result["player1_rank_after"],
        "player2_rank_after": result["player2_rank_after"],
        "created_at": (
            result["created_at"].isoformat() if result.get("created_at") else None
        ),
    }


def game_results_serializer(results) -> list:
    return [game_result_serializer(result) for result in results]
