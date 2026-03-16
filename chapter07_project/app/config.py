"""应用配置 —— 集中管理所有配置项"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    使用 pydantic-settings 管理配置

    优先级：环境变量 > .env 文件 > 默认值
    """

    app_name: str = "Todo App"
    app_version: str = "1.0.0"
    debug: bool = True

    # 数据库
    database_url: str = "sqlite:///./todo_app.db"

    # JWT 认证
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = {"env_file": ".env"}


# 全局配置单例
settings = Settings()
