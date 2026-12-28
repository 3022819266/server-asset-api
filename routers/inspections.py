from fastapi import APIRouter, Depends, HTTPException

from dependencies import get_connection
from schemas import InspectionRecord
from services import inspections as inspection_service

router = APIRouter()


@router.post("/assets/{asset_id}/inspect", response_model=InspectionRecord)
async def inspect_asset(
    asset_id: int,
    connection=Depends(get_connection),
):
    record = await inspection_service.inspect_asset(connection, asset_id)
    if record is None:
        raise HTTPException(status_code=404, detail="asset not found")
    return record


@router.get("/assets/{asset_id}/inspections", response_model=list[InspectionRecord])
async def list_inspection_results(
    asset_id: int,
    connection=Depends(get_connection),
):
    results = inspection_service.list_inspection_results(connection, asset_id)
    if results is None:
        raise HTTPException(status_code=404, detail="asset not found")
    return results