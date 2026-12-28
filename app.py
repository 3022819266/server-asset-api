from contextlib import asynccontextmanager
from fastapi import FastAPI
import db
import dependencies
from routers.health import router as health_router
from routers.assets import router as assets_router
from routers.inspections import router as inspections_router



@asynccontextmanager
async def lifespan(app: FastAPI):
    connection = db.connect(dependencies.db_path)
    try:
        db.initialize_db(connection)
    finally:
        connection.close()
    yield
#这是在数据库连接开始前的初始化

app = FastAPI(
    title="Server Asset API",
    version="1.0",
    lifespan=lifespan,
)#创建一个fastapi应用。fastapi是一个用来构建http api的python web框架
app.include_router(health_router)
app.include_router(assets_router)
app.include_router(inspections_router)

