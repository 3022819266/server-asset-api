from ipaddress import IPv4Address
from typing import Literal
from pydantic import BaseModel, Field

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

class AssetUpdate(BaseModel):
    hostname :str|None = Field(default=None,min_length=1,max_length=100)
    ip: IPv4Address|None=None
    os: str|None = Field(default=None,min_length=1,max_length=100)
    environment: Literal["dev","prod","test"] |None = None
#定义更新模型

class InspectionRecord(BaseModel):
    id:int
    asset_id:int
    status_code:int|None=None
    elapsed_ms:float
    error:Literal['timeout','request_failed']|None=None
    checked_at:str
