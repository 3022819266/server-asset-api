from string import whitespace

import httpx2
import inspector
import asyncio


def test_inspector():
    def handel(request):
        return httpx2.Response(204,request = request)
    #这里是使用httpx2.Response构造一个响应直接跳过了连接，返回状态码204，并且用request将原本的请求和这个响应关联

    async def run_test():
        transport = httpx2.MockTransport(handel)
        #这里是直接把请求交给上面的handel处理正常情况下回进入到网络中但这里为了测试所以直接传给上面处理
        #也就是在创建模拟传输层

        async with httpx2.AsyncClient(transport=transport) as client:
            return await inspector.inspect_target("http://127.0.0.1", client)
        #这里是在创建异步http客户端并且使用上面的的模拟传输层

    result = asyncio.run(run_test())
    #随后创建一个事件循环
    assert result.status_code == 204
    assert result.error is None
    assert result.elapsed_ms >= 0

def test_inspector_timeout():
    def handel(request):
        raise httpx2.ReadTimeout("timeout")
    async def run_test():
        transport = httpx2.MockTransport(handel)
        async with httpx2.AsyncClient(transport=transport) as client:
            return await inspector.inspect_target("http://127.0.0.1", client)
    result = asyncio.run(run_test())
    assert result.status_code is None
    assert result.error == "timeout"
    assert result.elapsed_ms >= 0

def test_inspector_request_failed():
    def handel(request):
        raise httpx2.RequestError("request failed")
    async def run_test():
        transport = httpx2.MockTransport(handel)
        async with httpx2.AsyncClient(transport=transport) as client:
            return await inspector.inspect_target("http://127.0.0.1", client)
    result = asyncio.run(run_test())
    assert result.status_code is None
    assert result.error == "request failed"
    assert result.elapsed_ms >= 0
