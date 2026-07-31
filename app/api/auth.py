from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_parent
from app.models.entities import Parent
from app.response import ok
from app.schemas.auth import LoginIn, ParentOut, RegisterIn
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    token, parent = auth_service.register(db, data)
    return ok({"token": token, "parent": ParentOut.model_validate(parent).model_dump(mode="json")})


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    token, parent = auth_service.login(db, data)
    return ok({"token": token, "parent": ParentOut.model_validate(parent).model_dump(mode="json")})


@router.get("/me")
def me(parent: Parent = Depends(get_current_parent)):
    return ok(ParentOut.model_validate(parent).model_dump(mode="json"))
