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
        result = connection.execute("""
        select  name from sqlite_master where type = 'table' and name = 'assets'""").fetchone()
        assert result is not None
        assert result["name"] == "assets"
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
        result = connection.execute("""
        pragma table_info(assets)""").fetchall() #这是在查询表里面有那些字段
        records = [row["name"] for row in result]
        assert result is not None
        assert records == ['id', 'hostname', 'ip', 'os', 'environment']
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
