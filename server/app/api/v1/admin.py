from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.api.deps import DbDep, require_admin
from app.models import User
from app.schemas.auth import AdminUser
from app.schemas.errors import error_responses

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
    responses=error_responses(401, 403),
)


@router.get("/users", response_model=list[AdminUser])
def get_users(db: DbDep) -> list[User]:
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return users
