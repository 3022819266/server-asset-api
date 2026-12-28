import sqlite3
import os
from fastapi import HTTPException
import db
from pathlib import Path

db_path = Path(os.getenv("ASSETS_DB_PATH", db.default_db_path))

async def get_connection():
    try:
        connection = db.connect(db_path)
    except sqlite3.Error as e:
        raise HTTPException(status_code=503, detail="Database unavailable") from e

    try:
        yield connection
    finally:
        connection.close()
#这一步是让每个需要数据库连接的路由通过他来获取连接，他是每个路由的依赖