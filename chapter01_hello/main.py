"""
第1章：Hello FastAPI - 最小应用
=================================
学习目标：
  1. 了解 FastAPI 是什么
  2. 创建第一个 FastAPI 应用
  3. 定义 GET 路由
  4. 启动开发服务器

运行方式：
  uvicorn main:app --reload

访问：
  http://127.0.0.1:8000         -> {"message": "Hello, FastAPI!"}
  http://127.0.0.1:8000/docs    -> 自动生成的 Swagger 交互文档
  http://127.0.0.1:8000/redoc   -> 自动生成的 ReDoc 文档
"""

from fastapi import FastAPI

# 创建 FastAPI 应用实例
app = FastAPI(
    title="Todo App - 第1章",
    description="我的第一个 FastAPI 应用",
    version="0.1.0",
)


# 定义根路由 —— 使用装饰器将函数绑定到 HTTP GET 方法和 "/" 路径
@app.get("/")
def read_root():
    """根路径，返回欢迎信息"""
    return {"message": "Hello, FastAPI!"}


# 定义第二个路由
@app.get("/about")
def about():
    """关于页面"""
    return {
        "app": "Todo App",
        "chapter": 1,
        "description": "这是一个用于学习 FastAPI 的待办事项应用",
    }


# ============================================================
# 知识点总结：
# 1. FastAPI() 创建应用实例，可以传入 title、description 等元信息
# 2. @app.get("/path") 装饰器将函数注册为 GET 请求的处理函数
# 3. 函数直接返回 dict，FastAPI 自动转换为 JSON 响应
# 4. uvicorn 是 ASGI 服务器，--reload 参数开启热重载（开发模式）
# 5. /docs 和 /redoc 是 FastAPI 自动生成的 API 文档
# ============================================================
