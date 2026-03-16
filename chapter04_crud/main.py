"""
第4章：完整的内存版 CRUD 应用
=================================
学习目标：
  1. 完整的 CRUD（创建/读取/更新/删除）操作
  2. 正确使用 HTTP 方法：POST / GET / PUT / DELETE
  3. HTTP 状态码与错误处理（HTTPException）
  4. 使用枚举类型

运行方式：
  cd chapter04_crud
  uvicorn main:app --reload --port 8003

推荐在 http://127.0.0.1:8003/docs 中交互式测试所有接口
"""

from datetime import datetime
from enum import Enum

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Todo App - 第4章", version="0.4.0")


# ---- 1. 枚举类型：定义优先级 ----
class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# ---- 2. Pydantic 模型 ----
class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="")
    priority: Priority = Field(default=Priority.medium)


class TodoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    priority: Priority | None = None
    completed: bool | None = None


class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    priority: Priority
    completed: bool
    created_at: datetime
    updated_at: datetime | None = None


# ---- 3. 数据存储 ----
todos_db: dict[int, dict] = {}
next_id = 1


# ---- 4. 辅助函数 ----
def find_todo_or_404(todo_id: int) -> dict:
    """查找 Todo，不存在则抛出 404 异常"""
    if todo_id not in todos_db:
        raise HTTPException(status_code=404, detail=f"Todo {todo_id} not found")
    return todos_db[todo_id]


# ---- 5. CRUD 接口 ----

# CREATE
@app.post("/todos/", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate):
    """创建新的待办事项"""
    global next_id
    now = datetime.now()
    new_todo = {
        "id": next_id,
        **todo.model_dump(),
        "completed": False,
        "created_at": now,
        "updated_at": None,
    }
    todos_db[next_id] = new_todo
    next_id += 1
    return new_todo


# READ - 列表（支持过滤和分页）
@app.get("/todos/", response_model=list[TodoResponse])
def list_todos(
    completed: bool | None = Query(default=None, description="按完成状态过滤"),
    priority: Priority | None = Query(default=None, description="按优先级过滤"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    """
    获取待办事项列表

    支持按 completed、priority 过滤，以及 skip/limit 分页
    """
    results = list(todos_db.values())

    if completed is not None:
        results = [t for t in results if t["completed"] == completed]
    if priority is not None:
        results = [t for t in results if t["priority"] == priority]

    return results[skip : skip + limit]


# READ - 单个
@app.get("/todos/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int):
    """根据 ID 获取单个待办事项"""
    return find_todo_or_404(todo_id)


# UPDATE
@app.put("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo_update: TodoUpdate):
    """
    更新待办事项

    只更新传入的字段（exclude_unset=True）
    """
    todo = find_todo_or_404(todo_id)
    update_data = todo_update.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    todo.update(update_data)
    todo["updated_at"] = datetime.now()
    return todo


# DELETE
@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    """
    删除待办事项

    成功返回 204 No Content（无响应体）
    """
    find_todo_or_404(todo_id)
    del todos_db[todo_id]


# ---- 6. 额外的实用接口 ----

@app.patch("/todos/{todo_id}/toggle", response_model=TodoResponse)
def toggle_todo(todo_id: int):
    """切换待办事项的完成状态"""
    todo = find_todo_or_404(todo_id)
    todo["completed"] = not todo["completed"]
    todo["updated_at"] = datetime.now()
    return todo


@app.get("/stats/")
def get_stats():
    """获取统计信息"""
    todos = list(todos_db.values())
    total = len(todos)
    completed = sum(1 for t in todos if t["completed"])
    return {
        "total": total,
        "completed": completed,
        "pending": total - completed,
        "by_priority": {
            p.value: sum(1 for t in todos if t["priority"] == p) for p in Priority
        },
    }


# ============================================================
# 知识点总结：
# 1. HTTP 方法语义：POST=创建, GET=读取, PUT=更新, DELETE=删除
# 2. HTTPException：抛出异常返回错误响应（404, 400 等）
# 3. status_code=201：创建成功返回 201
# 4. status_code=204：删除成功返回 204（无响应体）
# 5. PATCH：部分更新，这里用来切换完成状态
# 6. Enum 枚举：限制参数只能是预定义的值
# 7. 过滤 + 分页：实际项目中必备的功能
# ============================================================
