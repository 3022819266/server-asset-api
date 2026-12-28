import pytest
import db
from db import *

def test_connection(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        result = connection.execute("""
        select 1 as number""").fetchone()
        assert isinstance(connection, sqlite3.Connection)
        assert connection.row_factory == sqlite3.Row
        assert result["number"] == 1
        assert test_path.is_file()

    finally:
        connection.close()

def test_initialize(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        result1 = connection.execute("""
        select  name from sqlite_master where type = 'table' and name = 'assets'""").fetchone()
        result2 = connection.execute("""
        select name from sqlite_master where type = 'table' and name = 'inspection_results'""").fetchone()
        assert result1 is not None
        assert result1["name"] == "assets"
        assert result2["name"] == "inspection_results"
    finally:
        connection.close()

def test_initialize_repeat(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        db.initialize_db(connection)
        result = connection.execute("""
        select name from sqlite_master where type = 'table' and name = 'assets'""").fetchone() #这里的sqlite_master 是自带的结构信息表
        #它记录着创建了那些表，创建了那些索引，创建了那些视图。每张表的建表sql
        assert result is not None
    finally:
        connection.close()

def test_initialize_table(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        result1 = connection.execute("""
        pragma table_info(assets)""").fetchall() #这是在查询表里面有那些字段
        records = [row["name"] for row in result1]
        assert result1 is not None
        assert records == ['id', 'hostname', 'ip', 'os', 'environment']
    finally:
        connection.close()

def test_initialize_table_inspection_results(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        result = connection.execute("""
        pragma table_info(inspection_results)""").fetchall()
        records = [row['name'] for row in result]
        foreign_key = connection.execute("""
        pragma foreign_key_list(inspection_results)""").fetchone()
        assert foreign_key is not None
        assert foreign_key["table"] == "assets"
        assert foreign_key["from"] == "assets_id"
        assert foreign_key["to"] == "id"
        assert foreign_key["on_delete"] == "CASCADE"
        assert records == ['id', 'assets_id', 'status_code', 'elapsed_ms', 'error', 'checked_at']
    finally:
        connection.close()

def test_insert(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        records = db.insert_asset(connection,"lzy","192.168.10.1","linux","dev")
        result = connection.execute("""
        select id,hostname,ip,os,environment from assets where id = ?""",(records,)).fetchone()
        assert result["hostname"] == "lzy"
        assert result["ip"] == "192.168.10.1"
        assert result["os"] == "linux"
        assert result["environment"] == "dev"
        assert result["id"] == records
    finally:
        connection.close()

def test_insert_inspection_result(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        asset = db.insert_asset(connection,"lzy","192.168.10.1","linux","dev")
        inspect_id = db.insert_inspection_result(connection,1,200,1.0,None)
        result = connection.execute("""
        select assets_id,status_code,elapsed_ms,error from inspection_results where id = ?""",(inspect_id,)).fetchone()
        assert result["assets_id"] == 1
        assert result["status_code"] == 200
        assert result["elapsed_ms"] == 1.0
        assert result["error"] is None
    finally:
        connection.close()

def test_insert_unexist_inspection_result(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        with pytest.raises(sqlite3.IntegrityError):
            db.insert_inspection_result(connection,999,200,1.0,None)
    finally:
        connection.close()

def test_fetch_asset(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        records_id = db.insert_asset(connection,"lzy","192.168.10.1","linux","dev")
        result = db.fetch_asset(connection,records_id)
        assert result["hostname"] == "lzy"
        assert result["ip"] == "192.168.10.1"
        assert result["os"] == "linux"
        assert result["environment"] == "dev"
    finally:
        connection.close()

def test_fetch_assets(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        records1_id = db.insert_asset(connection,"lzy","192.168.10.1","linux","dev")
        records2_id = db.insert_asset(connection,"lzy","192.168.10.2","centos","dev")
        result = db.fetch_assets(connection)
        assert result == [{'environment': 'dev',
  'hostname': 'lzy',
  'id': 1,
  'ip': '192.168.10.1',
  'os': 'linux'},
 {'environment': 'dev',
  'hostname': 'lzy',
  'id': 2,
  'ip': '192.168.10.2',
  'os': 'centos'}]

    finally:
        connection.close()

def test_fetch_inspection_result(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
      db.initialize_db(connection)
      asset = db.insert_asset(connection, "lzy", "192.168.10.1", "linux", "dev")
      inspect_id = db.insert_inspection_result(connection, asset, 200, 1.0, None)
      result = db.fetch_inspection_result(connection, inspect_id)
      assert result is not None
      assert result["id"] == inspect_id
      assert result["asset_id"] == asset
      assert result["status_code"] == 200
      assert result["elapsed_ms"] == 1.0
      assert result["error"] is None
      assert isinstance(result["checked_at"], str)
      assert result["checked_at"] != ""
      checked_at = result.pop("checked_at")
      assert checked_at != ""

      assert result == {
          "id": inspect_id,
          "asset_id": asset,
          "status_code": 200,
          "elapsed_ms": 1.0,
          "error": None,
      }

    finally:
        connection.close()

def test_fetch_inspection_results(tmp_path):
    test_path = tmp_path / "test.db"
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        asset1_id = db.insert_asset(
            connection, "web-01", "192.168.10.1", "linux", "dev"
        )
        asset2_id = db.insert_asset(
            connection, "web-02", "192.168.10.2", "centos", "dev"
        )
        first_id = db.insert_inspection_result(
            connection, asset1_id, 204, 1.5, None
        )
        second_id = db.insert_inspection_result(
            connection, asset1_id, None, 5000.0, "timeout"
        )
        other_id = db.insert_inspection_result(
            connection, asset2_id, 200, 2.0, None
        )
        results = db.fetch_inspection_results(connection, asset1_id)

        assert [item["id"] for item in results] == [second_id, first_id]
        assert all(item["asset_id"] == asset1_id for item in results)

        assert results[0]["status_code"] is None
        assert results[0]["elapsed_ms"] == 5000.0
        assert results[0]["error"] == "timeout"

        assert results[1]["status_code"] == 204
        assert results[1]["elapsed_ms"] == 1.5
        assert results[1]["error"] is None

        other_results = db.fetch_inspection_results(connection, asset2_id)
        assert [item["id"] for item in other_results] == [other_id]

        assert db.fetch_inspection_results(connection, 999) == []
    finally:
        connection.close()



def test_delete_asset(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        asset_id1 = db.insert_asset(connection,"lzy","192.168.10.1","linux","dev")
        asset_id2 = db.insert_asset(connection,"lzy","192.168.10.2","centos","dev")
        result1 = fetch_assets(connection)
        db.delete_asset(connection,asset_id1)
        result2 = fetch_assets(connection)
        assert result1 == [{'environment': 'dev',
  'hostname': 'lzy',
  'id': 1,
  'ip': '192.168.10.1',
  'os': 'linux'},
 {'environment': 'dev',
  'hostname': 'lzy',
  'id': 2,
  'ip': '192.168.10.2',
  'os': 'centos'}]
        assert result2 == [{'environment': 'dev',
  'hostname': 'lzy',
  'id': 2,
  'ip': '192.168.10.2',
  'os': 'centos'}]

    finally:
        connection.close()

def test_update_asset(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        asset_it = db.insert_asset(connection,"lzy","192.168.10.1","linux","dev")
        result1 = db.fetch_asset(connection,asset_it)
        update = db.update_asset(connection,asset_it,{"hostname":"ly"})
        result2 = db.fetch_asset(connection,asset_it)
        assert result1 == {'environment': 'dev',
 'hostname': 'lzy',
 'id': 1,
 'ip': '192.168.10.1',
 'os': 'linux'}
        assert result2 == {'environment': 'dev',
 'hostname': 'ly',
 'id': 1,
 'ip': '192.168.10.1',
 'os': 'linux'}
    finally:
        connection.close()

def test_check_database(tmp_path):
    test_path = tmp_path / 'test.db'
    connection = db.connect(test_path)
    try:
        db.initialize_db(connection)
        result = db.check_database(connection)
        assert result is True
    finally:
        connection.close()
