"""
第6章：用户认证 (JWT)
=================================
学习目标：
  1. 用户注册与密码哈希
  2. 用户登录与 JWT Token 生成
  3. 使用依赖注入保护路由
  4. 用户与 Todo 的关联

运行方式：
  cd chapter06_auth
  uvicorn main:app --reload --port 8005

测试流程：
  1. POST /register  注册用户
  2. POST /login     登录获取 token
  3. 在 /docs 页面点击 "Authorize" 按钮，输入 token
  4. 此后的请求会自动带上认证信息

依赖安装：
  pip install python-jose[cryptography] passlib[bcrypt] python-multipart
"""

from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

# ---- 1. 配置 ----
SECRET_KEY = "your-secret-key-change-in-production"  # 生产环境必须使用强密钥
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

DATABASE_URL = "sqlite:///./todo_auth.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 密码哈希工具
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 方案 —— 告诉 FastAPI 从哪里获取 token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


# ---- 2. 数据库模型 ----
class UserModel(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(200), nullable=False)
    is_active = Column(Boolean, default=True)

    # 一对多关系：一个用户有多个 Todo
    todos = relationship("TodoModel", back_populates="owner")


class TodoModel(Base):
    __tablename__ = "todos"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String(500), default="")
    completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    owner_id = Column(Integer, ForeignKey("users.id"))

    owner = relationship("UserModel", back_populates="todos")


Base.metadata.create_all(bind=engine)


# ---- 3. Pydantic 模型 ----
class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)


class UserResponse(BaseModel):
    id: int
    username: str
    is_active: bool

    model_config = {"from_attributes": True}


class TodoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="")


class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
    created_at: datetime
    owner_id: int

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str


# ---- 4. 工具函数 ----
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def hash_password(password: str) -> str:
    """将明文密码转换为哈希值"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码是否匹配"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict) -> str:
    """创建 JWT Token"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


# ---- 5. 认证依赖 —— 核心！----
def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> UserModel:
    """
    从 JWT Token 中解析当前用户

    这是一个依赖项，注入到需要认证的路由中
    Depends(oauth2_scheme) 会自动从请求头提取 Bearer Token
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(UserModel).filter(UserModel.username == username).first()
    if user is None:
        raise credentials_exception
    return user


# ---- 6. FastAPI 应用 ----
app = FastAPI(title="Todo App - 第6章", version="0.6.0")


# 用户注册（公开接口）
@app.post("/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    """注册新用户"""
    existing = db.query(UserModel).filter(UserModel.username == user.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    db_user = UserModel(
        username=user.username,
        hashed_password=hash_password(user.password),
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


# 用户登录（公开接口）
@app.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """
    用户登录，返回 JWT Token

    注意：使用 OAuth2PasswordRequestForm 接收表单数据（不是 JSON）
    """
    user = db.query(UserModel).filter(UserModel.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )

    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}


# 获取当前用户信息（需要认证）
@app.get("/me", response_model=UserResponse)
def read_current_user(current_user: UserModel = Depends(get_current_user)):
    """获取当前登录用户信息"""
    return current_user


@app.post("/todos/", response_model=TodoResponse, status_code=201)
def create_todo(
    todo: TodoCreate,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建待办事项（归属当前用户）"""
    db_todo = TodoModel(
        title=todo.title,
        description=todo.description,
        owner_id=current_user.id,
    )
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    return db_todo


@app.get("/todos/", response_model=list[TodoResponse])
def list_todos(
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """获取当前用户的所有待办事项"""
    return db.query(TodoModel).filter(TodoModel.owner_id == current_user.id).all()


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(
    todo_id: int,
    current_user: UserModel = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除待办事项（只能删除自己的）"""
    todo = (
        db.query(TodoModel)
        .filter(TodoModel.id == todo_id, TodoModel.owner_id == current_user.id)
        .first()
    )
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    db.delete(todo)
    db.commit()


# ============================================================
# 知识点总结：
# 1. 密码安全：永远不存明文密码，使用 bcrypt 哈希
# 2. JWT Token：无状态认证，服务端不需要存储 session
# 3. OAuth2PasswordBearer：FastAPI 内置的 OAuth2 密码模式支持
# 4. 依赖链：get_current_user 依赖 oauth2_scheme 和 get_db
# 5. relationship()：SQLAlchemy 的关联关系（一对多）
# 6. ForeignKey：外键，将 Todo 关联到 User
# 7. 数据隔离：用户只能看到和操作自己的 Todo
# ============================================================
