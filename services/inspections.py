import httpx2
import db
import inspector

async def inspect_asset(connection,asset_id):
    asset = db.fetch_asset(connection,asset_id)
    if asset is None:
       return None
    target_url = f"http://{asset["ip"]}"
    async with httpx2.AsyncClient(timeout=5.0) as client:
        result = await inspector.inspect_target(target_url, client)
    inspection_id = db.insert_inspection_result(connection,asset_id,result.status_code,result.elapsed_ms,result.error)
    new_record = db.fetch_inspection_result(connection,inspection_id)
    return new_record
#触发这个路由后他会检查目标的http请求并且构造一个url最后由inspector里面的inspectionRecord模型返回最后结果

def list_inspection_results(connection,asset_id:int):
    asset = db.fetch_asset(connection,asset_id)
    if asset is None:
        return None
    results = db.fetch_inspection_results(connection,asset_id)
    return results
