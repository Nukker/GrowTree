from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.entities import Parent
from app.response import AppError
from app.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_parent(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Parent:
    """Resolve the authenticated parent from the Bearer token, or raise 401."""
    if credentials is None:
        raise AppError("未登录", status_code=401, code=401)
    parent_id = decode_access_token(credentials.credentials)
    if parent_id is None:
        raise AppError("登录已失效，请重新登录", status_code=401, code=401)
    parent = db.get(Parent, parent_id)
    if parent is None:
        raise AppError("用户不存在", status_code=401, code=401)
    return parent
