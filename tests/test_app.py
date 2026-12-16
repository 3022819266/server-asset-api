import pytest
from fastapi.testclient import TestClient
from app import app,assets,update_asset#从 app.py 文件导入 FastAPI 应用对象 app

client = TestClient(app) #创建测试客户端括号里面填写要测试的对象

@pytest.fixture(autouse=True)
def clear_assets():
    assets.clear()
    yield
    #yield 是测试准备和测试清理之间的分界点，同时它会暂停 fixture，等测试执行完成后再恢复
    #这个装饰器起到一个自动清理的作用因为设置了autouse

def test_health_returns_ok():
    response = client.get("/health") #这一步模拟发送GET /health
    assert response.status_code == 200 #验证返回的状态码
    assert response.json() == {"status": "ok"} #验证相应的json内容是正确的

def test_create_returns_created_asset():
    response = client.post("/assets", json={"hostname": "web-01",
            "ip": "192.168.1.10",
            "os": "Ubuntu 22.04",})
    assert response.status_code == 201
    assert response.json() == {"id": 1,
        "hostname": "web-01",
        "ip": "192.168.1.10",
        "os": "Ubuntu 22.04",
        "environment": "dev",}

def test_list_assets_empty():
    response = client.get("/assets")
    assert response.status_code == 200
    assert response.json() == []

def test_list_assets():
    client.post("/assets",json = {
            "hostname": "web-01",
            "ip": "192.168.1.10",
            "os": "Ubuntu 22.04",
        },)
    response = client.get("/assets")
    assert response.status_code == 200
    assert response.json() == [{'environment': 'dev',
  'hostname': 'web-01',
  'id': 1,
  'ip': '192.168.1.10',
  'os': 'Ubuntu 22.04'}]

def test_get_assets_empty():
    response = client.get("/assets/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "asset not found"}

def test_get_assets():
    create_response = client.post("/assets",json = {"hostname": "web-01",
            "ip": "192.168.1.10",
            "os": "Ubuntu 22.04",})
    created_response = create_response.json()
    response = client.get(f"/assets/{created_response['id']}")
    assert response.status_code == 200
    assert response.json() == {'environment': 'dev',
 'hostname': 'web-01',
 'id': 1,
 'ip': '192.168.1.10',
 'os': 'Ubuntu 22.04'}

def test_update_assets():
    create_response = client.post("/assets",json = {"hostname": "web-01",
            "ip": "192.168.1.10",
            "os": "Ubuntu 22.04",})
    created_response = create_response.json()
    response = client.patch(f"assets/{created_response['id']}",json={"environment": "prod",})
    assert response.status_code == 200
    assert response.json()== {
        "id": 1,
        "hostname": "web-01",
        "ip": "192.168.1.10",
        "os": "Ubuntu 22.04",
        "environment": "prod",
    }

def test_update_asset_update():
    response = client.patch("assets/999",json={"hostname": "web-01",})
    assert response.status_code == 404
    assert response.json() == {"detail": "asset not found"}

def test_delete_assets():
    create_response = client.post("/assets",json = {"hostname": "web-01","ip":"192.168.10.1","os": "Ubuntu 22.04"})
    assert create_response.status_code == 201
    created_response = create_response.json()
    response = client.delete(f"/assets/{created_response['id']}")
    assert response.status_code == 204
    assert response.content == b""
    detail_response = client.get(f"/assets/{created_response['id']}")
    assert detail_response.status_code == 404

def test_delete_asset_empty():
    response = client.delete(f"/assets/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "asset not found"}




