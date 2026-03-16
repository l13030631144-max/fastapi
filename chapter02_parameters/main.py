"""
第2章：路径参数与查询参数
=================================
学习目标：
  1. 路径参数（Path Parameters）—— URL 中的动态部分
  2. 查询参数（Query Parameters）—— URL 中 ? 后面的键值对
  3. 参数类型自动校验
  4. 可选参数与默认值

运行方式：
  cd chapter02_parameters
  uvicorn main:app --reload --port 8001

测试 URL：
  http://127.0.0.1:8001/todos/1           -> 路径参数
  http://127.0.0.1:8001/todos/abc         -> 类型校验错误（期望 int）
  http://127.0.0.1:8001/todos/?skip=0&limit=5  -> 查询参数
  http://127.0.0.1:8001/search/?keyword=学习    -> 搜索
"""

from fastapi import FastAPI, Path, Query

app = FastAPI(title="Todo App - 第2章", version="0.2.0")

# 模拟数据
fake_todos = [
    {"id": 1, "title": "学习 FastAPI", "completed": False},
    {"id": 2, "title": "写第一个接口", "completed": True},
    {"id": 3, "title": "学习路径参数", "completed": False},
    {"id": 4, "title": "学习查询参数", "completed": False},
    {"id": 5, "title": "学习 Pydantic", "completed": False},
]


# ---- 1. 路径参数 ----
# {todo_id} 是路径中的动态部分，FastAPI 自动将其转换为函数参数
@app.get("/todos/{todo_id}")
def get_todo(
    todo_id: int = Path(..., title="Todo ID", description="待办事项的ID", ge=1),
):
    """
    根据 ID 获取单个待办事项

    - **todo_id**: 必须是 >= 1 的整数（Path 参数校验）
    """
    for todo in fake_todos:
        if todo["id"] == todo_id:
            return todo
    return {"error": "Todo not found"}


# ---- 2. 查询参数 ----
# 函数参数如果不在路径中出现，就自动成为查询参数
@app.get("/todos/")
def list_todos(
    skip: int = Query(default=0, ge=0, description="跳过前N条"),
    limit: int = Query(default=10, ge=1, le=100, description="每页数量"),
):
    """
    获取待办事项列表，支持分页

    - **skip**: 跳过的条数，默认 0
    - **limit**: 返回的条数，默认 10，最大 100
    """
    return fake_todos[skip : skip + limit]


# ---- 3. 可选查询参数 ----
@app.get("/search/")
def search_todos(
    keyword: str = Query(..., min_length=2, description="搜索关键词"),
    completed: bool | None = Query(default=None, description="按完成状态过滤"),
):
    """
    搜索待办事项

    - **keyword**: 必填，搜索标题中包含该关键词的事项
    - **completed**: 可选，过滤完成/未完成的事项
    """
    results = [t for t in fake_todos if keyword in t["title"]]
    if completed is not None:
        results = [t for t in results if t["completed"] == completed]
    return {"keyword": keyword, "count": len(results), "results": results}


# ============================================================
# 知识点总结：
# 1. 路径参数：在路径中用 {param} 定义，函数参数同名接收
# 2. 查询参数：不在路径中的函数参数自动成为查询参数
# 3. 类型注解：FastAPI 根据类型自动校验（int, str, bool 等）
# 4. Path() 和 Query()：提供额外的校验规则（ge, le, min_length 等）
# 5. 可选参数：使用 xxx | None = None 表示可选
# 6. 参数校验失败时，FastAPI 自动返回 422 错误和详细信息
# ============================================================
