from importlib.metadata import always_iterable
from typing import Literal
import httpx2
from time import perf_counter
from pydantic import BaseModel


class InspectorResult(BaseModel):
    status_code :int|None=None
    elapsed_ms :float
    error : Literal['timeout','request failed'] | None=None
    #定义检测的响应模型

async def inspect_target(url,client: httpx2.AsyncClient):
    start_time = perf_counter()
    try:
        response = await client.get(url)
        status_code = response.status_code
        err = None
    except httpx2.TimeoutException:
        err = 'timeout'
        status_code = None
    except httpx2.RequestError:
        err = 'request failed'
        status_code = None
    elapsed_ms = (perf_counter() - start_time) * 1000
    return InspectorResult(status_code=status_code, elapsed_ms=elapsed_ms, error=err)
#这个检查函数负责检测对http连接的响应他分别检测三种状态正常状态，超时，请求失败





