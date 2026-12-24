import sqlite3
import pytest
from fastapi.testclient import TestClient
import app as app_model
from fastapi import HTTPException

import inspector


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / 'test.db'
    monkeypatch.setattr(app_model, 'db_path', db_path) #临时把原本app里面的db_path替换成这里的db_path
    with TestClient(app_model.app) as client:
        yield client




def test_health_returns_ok(client):
    response = client.get("/health") #这一步模拟发送GET /health
    assert response.status_code == 200 #验证返回的状态码
    assert response.json() == {"status": "ok"} #验证相应的json内容是正确的

def test_create_returns_created_asset(client):
    response = client.post("/assets", json={"hostname": "web-01",
            "ip": "192.168.1.10",
            "os": "Ubuntu 22.04",})
    assert response.status_code == 201
    assert response.json() == {"id": 1,
        "hostname": "web-01",
        "ip": "192.168.1.10",
        "os": "Ubuntu 22.04",
        "environment": "dev",}

def test_list_assets_empty(client):
    response = client.get("/assets")
    assert response.status_code == 200
    assert response.json() == []

def test_list_assets(client):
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

def test_get_assets_empty(client):
    response = client.get("/assets/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "asset not found"}

def test_get_assets(client):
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

def test_update_assets(client):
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

def test_update_asset_update(client):
    response = client.patch("assets/999",json={"hostname": "web-01",})
    assert response.status_code == 404
    assert response.json() == {"detail": "asset not found"}

def test_delete_assets(client):
    create_response = client.post("/assets",json = {"hostname": "web-01","ip":"192.168.10.1","os": "Ubuntu 22.04"})
    assert create_response.status_code == 201
    created_response = create_response.json()
    response = client.delete(f"/assets/{created_response['id']}")
    assert response.status_code == 204
    assert response.content == b""
    detail_response = client.get(f"/assets/{created_response['id']}")
    assert detail_response.status_code == 404

def test_delete_asset_empty(client):
    response = client.delete(f"/assets/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "asset not found"}

def test_check_health_database_error(client,monkeypatch):
    def fail_check_database(connection):
        raise sqlite3.Error("boom")
    monkeypatch.setattr(app_model.db, 'check_database', fail_check_database)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}

def test_check_health_unexist_connection(client,monkeypatch):
    monkeypatch.setattr(app_model, 'db_path',"/missing/test.db" )
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}

def test_check_health_depend(client,monkeypatch):
    def failed_connect(*args, **kwargs):
        raise sqlite3.Error("boom")
    monkeypatch.setattr(app_model.db, 'connect', failed_connect)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}

def test_inspect_unexist_asset(client,monkeypatch):
    called = False
    async def fake_asset(url,client):
        nonlocal called
        called = True
        return inspector.InspectorResult(
            status_code=204,
            elapsed_ms=1,
            error=None,
        )
    #上面这一部分是在用构造一个异步函数替换inspector里面的inspect_target，其中called是一个开关的作用，如果构造的模型
    #可以被正确响应，那么最后的called就是True,不能那么called还是保持False所以这个可以正确的验证巡检不存在的资产
    monkeypatch.setattr(app_model.inspector, 'inspect_target', fake_asset)
    response = client.post("/assets/999/inspect")
    assert response.status_code == 404
    assert response.json() == {"detail": "asset not found"}
    assert called is False

def test_inspect_asset(client,monkeypatch):
    created = client.post("/assets/",json = {"hostname": "web-01","ip":"192.168.10.1","os": "Ubuntu 22.04"}).json()
    seen = {}
    async def fake_asset(url,client):
        seen["url"] = url
        seen["client"] = client
        return inspector.InspectorResult(
            status_code=204,
            elapsed_ms=1,
            error=None,
        )
    monkeypatch.setattr(app_model.inspector, 'inspect_target', fake_asset)
    response = client.post(f"/assets/{created["id"]}/inspect")
    assert response.status_code == 200
    assert response.json() == {'elapsed_ms': 1.0, 'error': None, 'status_code': 204}
    assert seen["url"] == 'http://192.168.10.1'

