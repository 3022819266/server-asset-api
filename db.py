import sqlite3
from pathlib import Path

default_db_path = Path(__file__).parent / "assets.db"
def connect(default_path = default_db_path):
    connection = sqlite3.connect(default_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def initialize_db(connection):
    connection.execute("""
    create table if not exists assets(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hostname text not null
    check (length(trim(hostname))>0),
    ip text not null,
    os text not null
    check (length(trim(os))>0),
    environment text not null
    check (environment in ('dev','prod','test')));""")
    connection.execute("""
    create table if not exists inspection_results(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assets_id integer not null references assets(id) on delete cascade,
    status_code integer,
    elapsed_ms real not null
    check (elapsed_ms >= 0),
    error text
    check(error is null or error in ('timeout','request_failed')),
    checked_at text not null
    default current_timestamp) ;""")
    connection.commit()

def insert_asset(connection,hostname,ip,os,environment):
    cursor = connection.execute("""
    insert into assets
    (hostname,ip,os,environment)
    values (?,?,?,?)""",(hostname,ip,os,environment))
    connection.commit()
    return cursor.lastrowid

def insert_inspection_result(connection,asset_id,status_code,elapsed_ms,error,):
    cursor = connection.execute("""
    insert into inspection_results
    (assets_id, status_code, elapsed_ms, error)
    values (?,?,?,?)
    """,(asset_id, status_code, elapsed_ms, error))
    connection.commit()
    return cursor.lastrowid

def fetch_asset(connection,asset_id):
    row = connection.execute("""
    select id,hostname,ip,os,environment from assets where id = ?""",(asset_id,)).fetchone()
    if row is None:
        return None
    return dict(row)

def fetch_assets(connection):
    rows = connection.execute("""
    select id,hostname,ip,os,environment from assets order by id asc""").fetchall()
    assets = []
    for row in rows:
        assets.append(dict(row))
    return assets

def fetch_inspection_result(connection,inspection_result_id):
    row = connection.execute("""
    select id,assets_id as asset_id,status_code,elapsed_ms,error,checked_at from inspection_results where id = ?""",
                             (inspection_result_id,)).fetchone()
    if row is None:
        return None
    return dict(row)

def fetch_inspection_results(connection,asset_id):
    rows = connection.execute("""
    select id,assets_id as asset_id,status_code,elapsed_ms,error,checked_at from inspection_results where assets_id = ? order by id desc""",
                              (asset_id,)).fetchall()
    inspection_results = []
    for row in rows:
        inspection_results.append(dict(row))
    return inspection_results

def delete_asset(connection,asset_id):
    cursor = connection.execute("""
    delete from assets where id = ?""",(asset_id,))
    connection.commit()
    return cursor.rowcount >0

def update_asset(connection,asset_id,updates):
    cursor = connection.execute("""
    update assets set
    hostname = coalesce(?,hostname),
    ip = coalesce(?,ip),
    os = coalesce(?,os),
    environment = coalesce(?,environment)
    where id = ?""",(updates.get('hostname'),updates.get('ip'),updates.get('os'),updates.get('environment'),asset_id),)
    connection.commit()
    if cursor.rowcount == 0:
        return None
    return fetch_asset(connection,asset_id)

def check_database(connection):
    cursor = connection.execute("""
    select 1  as number""")
    row = cursor.fetchone()
    return row is not None and row[0] == 1


