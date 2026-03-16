"""用户路由 —— 用户信息相关接口"""

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..models import User
from ..schemas import UserResponse

router = APIRouter(prefix="/users", tags=["用户"])


@router.get("/me", response_model=UserResponse)
def get_current_user_info(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return current_user
