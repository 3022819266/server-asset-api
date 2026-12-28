import httpx2
from fastapi import APIRouter, Depends, HTTPException

import db
import inspector
from dependencies import get_connection
from schemas import InspectionRecord

router = APIRouter()

@router.post("/assets/{asset_id}/inspect",response_model=InspectionRecord)
async def inspect_asset(asset_id:int,connection=Depends(get_connection)):
    asset = db.fetch_asset(connection,asset_id)
    if asset is None:
        raise HTTPException(status_code=404,detail="asset not found")
    target_url = f"http://{asset["ip"]}"
    async with httpx2.AsyncClient(timeout=5.0) as client:
        result = await inspector.inspect_target(target_url, client)
    inspection_id = db.insert_inspection_result(connection,asset_id,result.status_code,result.elapsed_ms,result.error)
    new_record = db.fetch_inspection_result(connection,inspection_id)
    return new_record
#触发这个路由后他会检查目标的http请求并且构造一个url最后由inspector里面的inspectionRecord模型返回最后结果

@router.get("/assets/{asset_id}/inspections",response_model=list[InspectionRecord])
async def list_inspection_results(asset_id:int,connection=Depends(get_connection)):
    asset = db.fetch_asset(connection,asset_id)
    if asset is None:
        raise HTTPException(status_code=404,detail="asset not found")
    results = db.fetch_inspection_results(connection,asset_id)
    return results
