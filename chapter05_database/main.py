"""
第5章：数据库集成 (SQLAlchemy + SQLite)
=================================
学习目标：
  1. 使用 SQLAlchemy ORM 连接数据库
  2. 定义数据库模型（Table）
  3. 使用 Depends 实现依赖注入
  4. 数据库 Session 管理

运行方式：
  cd chapter05_database
  uvicorn main:app --reload --port 8004

首次运行会自动创建 todos.db 文件（SQLite 数据库）
"""

from datetime import datetime
from enum import Enum

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Column, DateTime, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

# ---- 1. 数据库配置 ----

# SQLite 数据库文件路径（相对于运行目录）
DATABASE_URL = "sqlite:///./todos.db"

# 创建数据库引擎
# connect_args={"check_same_thread": False} 是 SQLite 特有的配置
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# 创建 Session 工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 声明基类，所有数据库模型都继承它
Base = declarative_base()


# ---- 2. 数据库模型（SQLAlchemy Model）----
class TodoModel(Base):
    """数据库表定义 —— 对应数据库中的 todos 表"""

    __tablename__ = "todos"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(100), nullable=False)
    description = Column(String(500), default="")
    priority = Column(String(10), default="medium")
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, nullable=True)


# 创建所有表（如果不存在的话）
Base.metadata.create_all(bind=engine)


# ---- 3. Pydantic 模型（数据校验，和前几章一样）----
class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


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
    priority: str
    completed: bool
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}  # 允许从 ORM 对象转换


# ---- 4. 依赖注入：获取数据库 Session ----
def get_db():
    """
    数据库 Session 的依赖注入

    使用 yield 确保请求结束后 Session 正确关闭
    这是 FastAPI 依赖注入的核心模式
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---- 5. FastAPI 应用和路由 ----
app = FastAPI(title="Todo App - 第5章", version="0.5.0")


@app.post("/todos/", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate, db: Session = Depends(get_db)):
    """创建待办事项 —— 写入数据库"""
    db_todo = TodoModel(
        title=todo.title,
        description=todo.description,
        priority=todo.priority.value,
    )
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)  # 刷新以获取自增 ID 和默认值
    return db_todo


@app.get("/todos/", response_model=list[TodoResponse])
def list_todos(
    completed: bool | None = Query(default=None),
    priority: Priority | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """获取待办事项列表 —— 从数据库查询"""
    query = db.query(TodoModel)

    if completed is not None:
        query = query.filter(TodoModel.completed == completed)
    if priority is not None:
        query = query.filter(TodoModel.priority == priority.value)

    return query.offset(skip).limit(limit).all()


@app.get("/todos/{todo_id}", response_model=TodoResponse)
def get_todo(todo_id: int, db: Session = Depends(get_db)):
    """获取单个待办事项"""
    todo = db.query(TodoModel).filter(TodoModel.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@app.put("/todos/{todo_id}", response_model=TodoResponse)
def update_todo(todo_id: int, todo_update: TodoUpdate, db: Session = Depends(get_db)):
    """更新待办事项"""
    todo = db.query(TodoModel).filter(TodoModel.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")

    update_data = todo_update.model_dump(exclude_unset=True)
    if "priority" in update_data and update_data["priority"] is not None:
        update_data["priority"] = update_data["priority"].value

    for key, value in update_data.items():
        setattr(todo, key, value)

    todo.updated_at = datetime.now()
    db.commit()
    db.refresh(todo)
    return todo


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    """删除待办事项"""
    todo = db.query(TodoModel).filter(TodoModel.id == todo_id).first()
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    db.delete(todo)
    db.commit()


# ============================================================
# 知识点总结：
# 1. SQLAlchemy：Python 最流行的 ORM，支持多种数据库
# 2. 两套模型：SQLAlchemy Model（数据库表）+ Pydantic Model（数据校验）
# 3. from_attributes = True：允许 Pydantic 从 ORM 对象读取属性
# 4. Depends()：FastAPI 的依赖注入系统，核心特性之一
# 5. yield 依赖：用 try/finally 确保资源正确释放
# 6. db.add() -> db.commit() -> db.refresh()：ORM 的标准写入流程
# 7. db.query().filter()：ORM 查询语法
# ============================================================
