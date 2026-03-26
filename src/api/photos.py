from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status, Form, Response
from sqlalchemy.ext.asyncio import AsyncSession
from src.api.docs import error_responses
from src.core.db_settings import get_db
from src.core.storage import upload_file_to_minio, build_file_url, delete_file_from_minio
from src.api.schemas.photos import ImageReturn, ImageReturnSafe
from src.api.schemas.config import JWTResult
from src.core.auth_utils import get_current_user
from src.core.db_settings import get_db
from sqlalchemy import select, update, func
from src.models.models import UserModel, UserPhotoModel
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select, desc

router = APIRouter(prefix="/photos", tags=["photos"])


@router.post(
    "/upload",
    response_model=ImageReturn,
    status_code=status.HTTP_201_CREATED,
    summary="Загрузить фото",
    description="Загружает фотографию пользователя. Можно пометить как основную (аватар).",
    responses=error_responses(400, 401, 403, 404, 422),
)
async def upload_photo(
    file: UploadFile = File(...),
    is_primary: bool = Form(...),
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not user:
        raise HTTPException(status_code=404)

    if not user.is_active:
        raise HTTPException(status_code=403)

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400)

    storage_key = await run_in_threadpool(
        upload_file_to_minio,
        file,
        current_user.t_id,
    )

    if is_primary:
        primary_photo = await db.scalar(
            select(UserPhotoModel).where(
                UserPhotoModel.t_id == current_user.t_id,
                UserPhotoModel.is_primary.is_(True)
            )
        )

        if primary_photo:
            # просто обновляем аватар
            primary_photo.storage_key = storage_key
            photo = primary_photo

        else:
            # считаем общее количество фото
            photos_count = await db.scalar(
                select(func.count(UserPhotoModel.id)).where(
                    UserPhotoModel.t_id == current_user.t_id
                )
            )

            if photos_count >= 5:
                raise HTTPException(status_code=400)

            photo = UserPhotoModel(
                t_id=current_user.t_id,
                storage_key=storage_key,
                is_primary=True,
            )
            db.add(photo)

        await db.flush()

        user.avatar_source = storage_key
        user.avatar_id = photo.id

    else:
        photos_count = await db.scalar(
            select(func.count(UserPhotoModel.id)).where(
                UserPhotoModel.t_id == current_user.t_id
            )
        )

        if photos_count >= 5:
            raise HTTPException(status_code=400)

        photo = UserPhotoModel(
            t_id=current_user.t_id,
            storage_key=storage_key,
            is_primary=False,
        )
        db.add(photo)

    await db.commit()
    await db.refresh(photo)

    return ImageReturn.model_validate(photo)


@router.delete(
    "/delete/{photo_id}",
    response_class=Response,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить фото",
    description="Удаляет фотографию пользователя по `photo_id`.",
    responses=error_responses(401, 403, 404, 422),
)
async def delete_photo(
    photo_id: int,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not user:
        raise HTTPException(status_code=404)

    if not user.is_active:
        raise HTTPException(status_code=403)

    photo = await db.scalar(
        select(UserPhotoModel).where(
            UserPhotoModel.id == photo_id,
            UserPhotoModel.t_id == current_user.t_id,
        )
    )
    if not photo:
        raise HTTPException(status_code=404)

    if photo.t_id != current_user.t_id and current_user.role != "ADMIN":
        raise HTTPException(status_code=403)

    storage_key = photo.storage_key
    was_primary = photo.is_primary

    await db.delete(photo)
    await db.flush()

    if was_primary:
        user.avatar_source = None
        user.avatar_id = None

    await db.commit()

    await run_in_threadpool(delete_file_from_minio, storage_key)

    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get(
    "/{user_t_id}",
    status_code=status.HTTP_200_OK,
    response_model=list[ImageReturnSafe],
    summary="Получить альбом пользователя",
    description="Возвращает все фото пользователя, сначала основное.",
    responses=error_responses(401, 403, 404, 422),
)
async def get_album(
    user_t_id: str,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not user:
        raise HTTPException(status_code=404)

    if not user.is_active:
        raise HTTPException(status_code=403)

    target_user = await db.scalar(
        select(UserModel).where(UserModel.t_id == user_t_id)
    )
    if not target_user:
        raise HTTPException(status_code=404)

    if not target_user.is_active:
        raise HTTPException(status_code=403)

    result = await db.scalars(
        select(UserPhotoModel)
        .where(UserPhotoModel.t_id == user_t_id)
        .order_by(desc(UserPhotoModel.is_primary), UserPhotoModel.id.asc())
    )
    photos = result.all()

    return [ImageReturnSafe.model_validate(photo) for photo in photos]


@router.get(
    "/photo/{photo_id}",
    status_code=status.HTTP_200_OK,
    response_model=ImageReturnSafe,
    summary="Получить фото по ID",
    description="Возвращает одну фотографию по идентификатору.",
    responses=error_responses(401, 403, 404, 422),
)
async def get_photo(
    photo_id: int,
    current_user: JWTResult = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(
        select(UserModel).where(UserModel.t_id == current_user.t_id)
    )
    if not user:
        raise HTTPException(status_code=404)

    if not user.is_active:
        raise HTTPException(status_code=403)

    photo = await db.scalar(
        select(UserPhotoModel).where(UserPhotoModel.id == photo_id)
    )
    if not photo:
        raise HTTPException(status_code=404)

    target_user = await db.scalar(
        select(UserModel).where(UserModel.t_id == photo.t_id)
    )
    if not target_user:
        raise HTTPException(status_code=404)

    if not target_user.is_active:
        raise HTTPException(status_code=403)

    return ImageReturnSafe.model_validate(photo)

