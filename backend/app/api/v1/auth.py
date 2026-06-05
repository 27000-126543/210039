from fastapi import APIRouter, Depends, HTTPException, status
from datetime import timedelta
from sqlalchemy.orm import Session

from app.config import settings
from app.db.session import get_db
from app.schemas import (
    UserCreate,
    UserResponse,
    UserLogin,
    Token,
    SuccessResponse,
)
from app.services import UserService
from app.core.security import (
    create_access_token,
    create_refresh_token,
    get_current_user,
)
from app.models import User

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=SuccessResponse[UserResponse])
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    user_service = UserService(db)
    
    existing_user = user_service.get_user_by_username(user_data.username)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在",
        )
    
    existing_email = user_service.get_user_by_email(user_data.email)
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="邮箱已注册",
        )
    
    user = user_service.create_user(user_data)
    return SuccessResponse(data=user, message="注册成功")


@router.post("/login", response_model=SuccessResponse[Token])
async def login(
    login_data: UserLogin,
    db: Session = Depends(get_db),
):
    user_service = UserService(db)
    user = user_service.authenticate_user(login_data.username, login_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户已被禁用",
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token, expires_in = create_access_token(
        subject={"user_id": str(user.id), "sub": user.username, "role": user.role},
        expires_delta=access_token_expires,
    )
    refresh_token = create_refresh_token(
        subject={"user_id": str(user.id), "sub": user.username}
    )
    
    return SuccessResponse(
        data=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            user=UserResponse.model_validate(user),
        ),
        message="登录成功",
    )


@router.get("/me", response_model=SuccessResponse[UserResponse])
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
):
    return SuccessResponse(data=current_user)


@router.post("/refresh", response_model=SuccessResponse[Token])
async def refresh_token(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token, expires_in = create_access_token(
        subject={"user_id": str(current_user.id), "sub": current_user.username, "role": current_user.role},
        expires_delta=access_token_expires,
    )
    refresh_token = create_refresh_token(
        subject={"user_id": str(current_user.id), "sub": current_user.username}
    )
    
    return SuccessResponse(
        data=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=expires_in,
            user=UserResponse.model_validate(current_user),
        ),
        message="Token刷新成功",
    )
