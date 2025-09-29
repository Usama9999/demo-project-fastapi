from ast import Dict
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, PrivateAttr


class UserModel(BaseModel):
    full_name: str
    email: str
    account_type: Literal["individual", "community"]
    username: str
    image: Optional[str] = None
    socialId: str | None = None
    password: str
    _verified: bool | None = PrivateAttr(default_factory=lambda: False)
    type: Literal["email", "social"]

    def to_dict(self):
        data = self.model_dump()
        data.update({"verified": self._verified, "role": "user", "disabled": False})
        return data
