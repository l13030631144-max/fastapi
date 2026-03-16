"""
第7章：项目重构 - Router 分层架构
=================================
学习目标：
  1. 使用 APIRouter 拆分路由到不同模块
  2. 项目分层：config / database / models / schemas / auth / routers
  3. 使用 pydantic-settings 管理配置
  4. 应用生命周期事件（lifespan）

项目结构：
  chapter07_project/
  ├── app/
  │   ├── __init__.py
  │   ├── main.py           <- 应用入口（本文件）
  │   ├── config.py          <- 配置管理
  │   ├── database.py        <- 数据库连接
  │   ├── models.py          <- SQLAlchemy 模型
  │   ├── schemas.py         <- Pydantic 模型
  │   ├── auth.py            <- 认证工具
  │   └── routers/
  │       ├── __init__.py
  │       ├── auth_router.py  <- 认证路由
  │       ├── todo_router.py  <- Todo 路由
  │       └── user_router.py  <- 用户路由
  └── .env                    <- 环境变量（可选）

运行方式：
  cd chapter07_project
  uvicorn app.main:app --reload --port 8006
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .routers import auth_router, todo_router, user_router


# ---- 1. 应用生命周期 ----
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理

    - startup：应用启动时执行（创建数据库表）
    - shutdown：应用关闭时执行（清理资源）
    """
    # 启动时：创建数据库表
    Base.metadata.create_all(bind=engine)
    print(f"  {settings.app_name} v{settings.app_version} started!")
    yield
    # 关闭时：可以在这里清理资源
    print(f"  {settings.app_name} shutting down...")


# ---- 2. 创建应用实例 ----
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)


# ---- 3. 中间件 ----
# CORS：允许前端跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应指定具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---- 4. 注册路由 ----
# 所有路由都挂载在 /api 前缀下
app.include_router(auth_router.router, prefix="/api")
app.include_router(user_router.router, prefix="/api")
app.include_router(todo_router.router, prefix="/api")


# ---- 5. 根路由 ----
@app.get("/")
def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "api_prefix": "/api",
    }


# ============================================================
# 知识点总结：
# 1. APIRouter：将路由拆分到不同模块，保持代码整洁
# 2. include_router()：将子路由注册到主应用，可添加公共前缀
# 3. 分层架构：每个文件只负责一个职责（单一职责原则）
# 4. pydantic-settings：从环境变量/.env 文件读取配置
# 5. lifespan：管理应用启动和关闭时的初始化/清理工作
# 6. CORSMiddleware：处理跨域请求，前后端分离项目必需
# 7. tags：为路由分组，在 API 文档中分类展示
# ============================================================
