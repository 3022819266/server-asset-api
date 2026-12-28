import sqlite3
from fastapi import APIRouter, Depends, HTTPException
import db
from dependencies import get_connection

router = APIRouter()

@router.get("/health")
async def health(connection = Depends(get_connection)):
    try:
         result = db.check_database(connection)
    except sqlite3.Error as e:
        raise HTTPException(status_code=503, detail="Database unavailable") from e
    if not result:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok"}
#定义一个fastapi路由函数，用来检测数据库的状态