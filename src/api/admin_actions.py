from fastapi import APIRouter, Depends, status, HTTPException, Query
from src.api.schemas.user import UserReturn
from src.api.schemas.actions import ReportReturn, ReportStatusUpdate
from src.api.schemas.chats import MessageReturn
from src.api.docs import error_responses
from src.api.schemas.config import JWTResult
from src.core.db_settings import get_db
from src.core.auth_utils import get_current_user
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.models import UserModel, ReportModel, MessageModel
from sqlalchemy import select, func
from typing import Optional

router = APIRouter(tags=['Admin Actions'])

@router.get("/profile/full/{t_id}", response_model=UserReturn,
            summary="Полный профиль пользователя",
            description=(
                    "Получение полной информации о пользователе"
            )
            )
async def get_profile(t_id: str, current_user: JWTResult = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)

    if not cur.is_active:
        raise HTTPException(status_code=403)

    stmt = await db.execute(select(UserModel).where(UserModel.t_id == t_id))
    user = stmt.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)

    return UserReturn.model_validate(user)

@router.get(
    "/profile/all",
    response_model=list[UserReturn],
    status_code=status.HTTP_200_OK,
    summary="Список пользователей",
    description="Возвращает пользователей с фильтром по активности.",
    responses=error_responses(401, 403, 422),
)
async def get_all_users(
    is_active: Optional[bool] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=20),
    offset: int = Query(default=0, ge=0),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.execute(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=403)

    if not cur.is_active:
        raise HTTPException(status_code=403)

    stmt = select(UserModel)

    if is_active is not None:
        stmt = stmt.where(UserModel.is_active == is_active)

    stmt = stmt.offset(offset).limit(limit)

    users = await db.execute(stmt)
    users = users.scalars().all()

    return [UserReturn.model_validate(user) for user in users]




@router.delete("/profile/block/{t_id}", status_code=status.HTTP_204_NO_CONTENT,
             summary="Заблокировать пользователя",
             description="Блокирует пользователя")
async def delete(t_id: str,
                 block_reason: str,
                 current_user: JWTResult = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):

    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)

    if not cur.is_active:
        raise HTTPException(status_code=403)

    stmt = await db.execute(select(UserModel).where(UserModel.t_id == t_id))
    user = stmt.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)

    user.is_active = False
    user.block_reason = block_reason
    await db.commit()



@router.post("/profile/restore/{t_id}", response_model=UserReturn, status_code=status.HTTP_200_OK,
             summary="Восстановить пользователя",
             description="Восстанавливает пользователя")
async def restore(t_id: str,
                 current_user: JWTResult = Depends(get_current_user),
                 db: AsyncSession = Depends(get_db)):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.execute(select(UserModel).where(UserModel.t_id == current_user.t_id))
    cur = cur.scalar_one_or_none()
    if not cur:
        raise HTTPException(status_code=404)

    if not cur.is_active:
        raise HTTPException(status_code=403)

    stmt = await db.execute(select(UserModel).where(UserModel.t_id == t_id))
    user = stmt.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404)

    user.is_active = True
    await db.commit()

    await db.refresh(user)

    return UserReturn.model_validate(user)


@router.get("/reports", response_model=list[ReportReturn], status_code=status.HTTP_200_OK,
            summary="Список жалоб",
            description="Получение жалоб с разными статусами")
async def get_reports(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=20),
    offset: int = Query(default=0, ge=0),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not cur:
        raise HTTPException(status_code=404)

    if not cur.is_active:
        raise HTTPException(status_code=403)

    stmt = select(ReportModel)

    if status_filter is not None:
        stmt = stmt.where(ReportModel.status == status_filter)

    stmt = (
        stmt
        .order_by(ReportModel.id.desc())
        .limit(limit)
        .offset(offset)
    )

    reports = await db.scalars(stmt)
    reports = reports.all()

    return [ReportReturn.model_validate(report) for report in reports]


@router.patch("/reports/{report_id}", response_model=ReportReturn,
              summary="Изменить статус жалобы",
              description="Измнение статуса жалобы")
async def update_report_status(
    report_id: int,
    data: ReportStatusUpdate,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not cur:
        raise HTTPException(status_code=404)

    if not cur.is_active:
        raise HTTPException(status_code=403)

    report = await db.scalar(
        select(ReportModel).where(ReportModel.id == report_id)
    )

    if not report:
        raise HTTPException(status_code=404)

    report.status = data.status

    # если жалобу одобрили
    if data.status == "ACCEPTED":

        count_reports = await db.scalar(
            select(func.count())
            .select_from(ReportModel)
            .where(
                ReportModel.target_id == report.target_id,
                ReportModel.status == "ACCEPTED"
            )
        )

        if count_reports >= 5:
            user = await db.scalar(
                select(UserModel).where(UserModel.t_id == report.target_id)
            )

            if user:
                user.is_active = False
                user.block_reason = "More than 5 accepted reports."
    await db.commit()
    await db.refresh(report)

    return ReportReturn.model_validate(report)


@router.get(
    "/messages/{message_id}",
    response_model=MessageReturn,
    status_code=status.HTTP_200_OK,
    summary="Сообщение по ID",
    description="Возвращает конкретное сообщение для модерации.",
    responses=error_responses(401, 403, 404, 422),
)
async def get_message_by_id(
    message_id: int,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    message = await db.scalar(
        select(MessageModel).where(MessageModel.id == message_id)
    )
    if not message:
        raise HTTPException(status_code=404)

    return MessageReturn.model_validate(message)


@router.post(
    "/profile/make-admin/{t_id}",
    response_model=UserReturn,
    status_code=status.HTTP_200_OK,
    summary="Назначить администратора",
    description="Меняет роль пользователя на ADMIN.",
    responses=error_responses(401, 403, 404, 422),
)
async def make_admin(
    t_id: str,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    cur = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not cur:
        raise HTTPException(status_code=404)
    if not cur.is_active:
        raise HTTPException(status_code=403)

    user = await db.scalar(
        select(UserModel).where(UserModel.t_id == t_id)
    )
    if not user:
        raise HTTPException(status_code=404)
    if not user.is_active:
        raise HTTPException(status_code=403)

    user.role = "ADMIN"
    await db.commit()
    await db.refresh(user)

    return UserReturn.model_validate(user)
