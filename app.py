import sqlite3
from ipaddress import IPv4Address
from typing import Literal
from contextlib import asynccontextmanager
import httpx2
from fastapi import FastAPI,HTTPException,Depends
from pydantic import BaseModel, Field
import os
from pathlib import Path
import db
import inspector

db_path = Path(os.getenv("ASSETS_DB_PATH", db.default_db_path))

@asynccontextmanager
async def lifespan(app: FastAPI):
    connection = db.connect(db_path)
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

# setup_connection = db.connect()
# db.initialize_db(setup_connection)
# setup_connection.close()
# #打开一个临时的assets链接，然后确保assets存在然后在关闭，如果数据库中的assets表不存在那么就会先创建在关闭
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




@app.get("/health")
async def health(connection = Depends(get_connection)):
    try:
         result = db.check_database(connection)
    except sqlite3.Error as e:
        raise HTTPException(status_code=503, detail="Database unavailable") from e
    if not result:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok"}

#定义一个fastapi路由函数，用来检测数据库的状态

class AssetCreate(BaseModel): #其中asset是自己定义的，basemodel是有pydantic自带的，这里自己定义的asset继承了basemodel
    hostname: str = Field(min_length=1, max_length=100)
    ip: IPv4Address
    os: str = Field(min_length=1, max_length=100)
    environment: Literal["dev", "prod","test"] = "dev"
#定义请求模型
#hostname：服务器名称，不能是空字符串
# ip：必须是合法 IPv4 地址
# os：操作系统，不能为空
# environment：只允许 dev、test 或 prod
#以上这些字段都是自己定义的
#而basemodel负责根据你定义的字段和类型，自动完成数据解析、校验、转换和默认值处理。校验失败时，
# Pydantic 会抛出 ValidationError；在 FastAPI 请求流程中，FastAPI 会把它转换成 HTTP 422 响应。
class AssetResponse(AssetCreate):
    id:int


@app.post("/assets",response_model=AssetResponse, status_code=201) #其中response_model起到限制作用,它规定最后返回的结果是怎么样的
#并且检验对应模型的字段
# status_code规定成功后的相应代码
async def create_asset(asset: AssetCreate ,connection=Depends(get_connection)):
    payload = asset.model_dump(mode = "json")
    asset_id = db.insert_asset(
            connection,
            payload["hostname"],
            payload["ip"],
            payload["os"],
            payload["environment"],
        )
    return db.fetch_asset(connection,asset_id)
#这一步是在当出发了FASTAPI的post方法中的对应路由时，生成一个id并且与原本的请求字段中的hostname ip os environment相互组合z
#最后由assetresponse这个模型返回最后的对应结果



@app.get("/assets",response_model=list[AssetResponse],)
async def list_assets(connection = Depends(get_connection)):
    return db.fetch_assets(connection)
#当触发这个路由后会列出所有的asset

@app.get("/assets/{asset_id}",response_model=AssetResponse)
async def get_asset(asset_id:int,connection = Depends(get_connection)):
        asset = db.fetch_asset(connection,asset_id)
        if asset is None:
            raise HTTPException(status_code=404,detail="asset not found")
        return asset
#触发这个路由会返回目标asset_id的asset


class AssetUpdate(BaseModel):
    hostname :str|None = Field(default=None,min_length=1,max_length=100)
    ip: IPv4Address|None=None
    os: str|None = Field(default=None,min_length=1,max_length=100)
    environment: Literal["dev","prod","test"] |None = None
#定义更新模型

@app.patch("/assets/{asset_id}",response_model=AssetResponse)
async def update_asset(asset_id:int,update:AssetUpdate ,connection=Depends(get_connection)):
    updates = update.model_dump(exclude_none=True,exclude_unset=True,mode="json")
    #这一步保留用户跟新的内容并且去除跟新内容为none的部分
    updated_asset = db.update_asset(connection,asset_id,updates)
    #这一步是在真正的更新新内容
    if updated_asset is None:
        raise HTTPException(status_code=404,detail="asset not found")
    return updated_asset
#当触发这个路由后会更新对应的asset


@app.delete("/assets/{asset_id}",status_code=204)
async def delete_asset(asset_id:int,connection=Depends(get_connection)):
      deleted = db.delete_asset(connection,asset_id)
      if not deleted :
          raise HTTPException(status_code=404,detail="asset not found")
      return None
#触发这个路由后删除对应的asset

class InspectionRecord(BaseModel):
    id:int
    asset_id:int
    status_code:int|None=None
    elapsed_ms:float
    error:Literal['timeout','request_failed']|None=None
    checked_at:str

@app.post("/assets/{asset_id}/inspect",response_model=InspectionRecord)
async def inspect_asset(asset_id:int,connection=Depends(get_connection)):
    asset = db.fetch_asset(connection,asset_id)
    if asset is None:
        raise HTTPException(status_code=404,detail="asset not found")
    target_url = f"http://{asset["ip"]}"
    async with httpx2.AsyncClient(timeout=5.0) as client:
        result = await inspector.inspect_target(target_url, client)
    inspection_id = db.insert_inspection_result(connection,asset_id,result.status_code,result.elapsed_ms,result.error)
    new_record = db.fetch_inspection_result(connection,inspection_id)
    return new_record
#触发这个路由后他会检查目标的http请求并且构造一个url最后由inspector里面的inspectionRecord模型返回最后结果

@app.get("/assets/{asset_id}/inspections",response_model=list[InspectionRecord])
async def list_inspection_results(asset_id:int,connection=Depends(get_connection)):
    asset = db.fetch_asset(connection,asset_id)
    if asset is None:
        raise HTTPException(status_code=404,detail="asset not found")
    results = db.fetch_inspection_results(connection,asset_id)
    return results


