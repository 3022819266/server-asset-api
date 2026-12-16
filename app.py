from fastapi import FastAPI
from ipaddress import IPv4Address
from typing import Literal
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel, Field
app = FastAPI(
    title="Server Asset API",
    version="1.0",
)
#创建一个fastapi应用。fastapi是一个用来构建http api的python web框架
@app.get("/health")
async def health():
    return {"status": "ok"}
#定义一个fastapi路由函数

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

assets:list[AssetResponse]=[]

@app.post("/assets",response_model=AssetResponse, status_code=201) #其中response_model起到限制作用,status_code规定成功后的相应代码
async def create_asset(asset: AssetCreate ):
    asset_id = len(assets) +1
    created_asset = AssetResponse(
        id=asset_id,
        **asset.model_dump(), #这里是吧asset response转换成字典的形式然后与id组合
    )

    assets.append(created_asset)

    return created_asset

@app.get("/assets",response_model=list[AssetResponse],)
async def list_assets():
    return assets

@app.get("/assets/{asset_id}",response_model=AssetResponse)
async def get_asset(asset_id:int):
    for asset in assets:
        if asset.id == asset_id:
            return asset
    raise HTTPException(status_code=404, detail="asset not found")

class AssetUpdate(BaseModel):
    hostname :str|None = Field(default=None,min_length=1,max_length=100)
    ip: IPv4Address|None=None
    os: str|None = Field(default=None,min_length=1,max_length=100)
    environment: Literal["dev","prod","test"] |None = None

@app.patch("/assets/{asset_id}",response_model=AssetResponse)
async def update_asset(asset_id:int,update:AssetUpdate ):
    for i,asset in enumerate(assets):
        if asset.id == asset_id:
            update_asset = update.model_dump( #这个写法是自带的
                exclude_unset=True, #这一条只保留用户更新的信息
                exclude_none=True, #这一条排除值为None的字段
            )
            updated_asset = asset.model_copy(
                update = update_asset,
            ) #这里先更新对饮的信息
            assets[i] = updated_asset #然后把原本的数据换成更新后的数据
            return updated_asset
    raise HTTPException(status_code=404, detail="asset not found")

@app.delete("/assets/{asset_id}",status_code=204)
async def delete_asset(asset_id:int):
    for i,asset in enumerate(assets):
        if asset.id == asset_id:
            assets.pop(i)
            return
    raise HTTPException(status_code=404, detail="asset not found")



