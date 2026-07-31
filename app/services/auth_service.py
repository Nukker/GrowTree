from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Parent
from app.response import AppError
from app.schemas.auth import LoginIn, RegisterIn
from app.security import create_access_token, hash_password, verify_password


def register(db: Session, data: RegisterIn) -> tuple[str, Parent]:
    exists = db.scalar(select(Parent).where(Parent.account == data.account))
    if exists:
        raise AppError("该账号已注册", status_code=409, code=409)
    parent = Parent(
        account=data.account,
        password_hash=hash_password(data.password),
        nickname=data.nickname or data.account,
    )
    db.add(parent)
    db.commit()
    db.refresh(parent)
    return create_access_token(parent.id), parent


def login(db: Session, data: LoginIn) -> tuple[str, Parent]:
    parent = db.scalar(select(Parent).where(Parent.account == data.account))
    if parent is None or not verify_password(data.password, parent.password_hash):
        raise AppError("账号或密码错误", status_code=401, code=401)
    return create_access_token(parent.id), parent
