"""
第3章：请求体与 Pydantic 模型
=================================
学习目标：
  1. 使用 Pydantic BaseModel 定义数据模型
  2. 接收 JSON 请求体
  3. 字段校验与默认值
  4. 响应模型（response_model）控制返回数据

运行方式：
  cd chapter03_pydantic
  uvicorn main:app --reload --port 8002

测试（使用 /docs 页面的 "Try it out" 按钮，或用 curl）：
  POST http://127.0.0.1:8002/todos/
  Body: {"title": "学习Pydantic", "description": "掌握数据校验"}
"""

from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="Todo App - 第3章", version="0.3.0")


# ---- 1. 定义 Pydantic 模型 ----

# 创建 Todo 时的请求模型（客户端发给服务器的数据）
class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100, description="待办事项标题")
    description: str = Field(default="", max_length=500, description="详细描述")
    completed: bool = Field(default=False, description="是否完成")

    # model_config 替代了 Pydantic v1 的 Config 内部类
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "title": "学习 FastAPI",
                    "description": "完成第3章的学习",
                    "completed": False,
                }
            ]
        }
    }


# 更新 Todo 时的请求模型（所有字段可选）
class TodoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    completed: bool | None = None


# 响应模型（服务器返回给客户端的数据）
class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
    created_at: datetime


# ---- 2. 内存数据存储 ----
todos_db: list[dict] = []
next_id = 1


# ---- 3. 接收请求体 ----

@app.post("/todos/", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate):
    """
    创建新的待办事项

    请求体是一个 JSON 对象，FastAPI 自动：
    1. 解析 JSON
    2. 用 TodoCreate 模型校验数据
    3. 校验失败返回 422 错误
    """
    global next_id
    new_todo = {
        "id": next_id,
        "title": todo.title,
        "description": todo.description,
        "completed": todo.completed,
        "created_at": datetime.now(),
    }
    todos_db.append(new_todo)
    next_id += 1
    return new_todo


@app.get("/todos/", response_model=list[TodoResponse])
def list_todos():
    """获取所有待办事项"""
    return todos_db


@app.put("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo_update: TodoUpdate):
    """
    更新待办事项

    - TodoUpdate 的字段都是可选的
    - 只更新客户端传入的字段（非 None 的字段）
    """
    for todo in todos_db:
        if todo["id"] == todo_id:
            update_data = todo_update.model_dump(exclude_unset=True)
            todo.update(update_data)
            return todo
    return {"error": "Todo not found"}


# ============================================================
# 知识点总结：
# 1. Pydantic BaseModel：定义数据结构，自动校验类型和约束
# 2. Field()：为字段添加校验规则（min_length, max_length, ge, le 等）
# 3. 请求体参数：函数参数类型为 BaseModel 子类时，自动从请求体解析
# 4. response_model：控制响应数据的结构，过滤掉多余字段
# 5. model_dump(exclude_unset=True)：只获取客户端显式传入的字段
# 6. status_code=201：自定义成功响应的状态码
# 7. model_config + json_schema_extra：为 API 文档提供示例数据
# ============================================================
