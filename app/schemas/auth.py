from datetime import datetime

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    account: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)
    nickname: str = Field(default="", max_length=64)


class LoginIn(BaseModel):
    account: str
    password: str


class TokenOut(BaseModel):
    token: str
    parent: "ParentOut"


class ParentOut(BaseModel):
    id: int
    account: str
    nickname: str
    created_at: datetime

    model_config = {"from_attributes": True}


TokenOut.model_rebuild()
