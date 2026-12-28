from fastapi import APIRouter, Depends, HTTPException

import db
from dependencies import get_connection
from schemas import AssetCreate, AssetResponse, AssetUpdate

router = APIRouter()

@router.post("/assets",response_model=AssetResponse, status_code=201) #其中response_model起到限制作用,它规定最后返回的结果是怎么样的
#并且检验对应模型的字段
# status_code规定成功后的相应代码
async def create_asset(asset: AssetCreate ,connection=Depends(get_connection)):
    payload = asset.model_dump(mode = "json")
    asset_id = db.insert_asset(
            connection,
            payload["hostname"],
            payload["ip"],
            payload["os"],
            payload["environment"],
        )
    return db.fetch_asset(connection,asset_id)
#这一步是在当出发了FASTAPI的post方法中的对应路由时，生成一个id并且与原本的请求字段中的hostname ip os environment相互组合z
#最后由assetresponse这个模型返回最后的对应结果



@router.get("/assets",response_model=list[AssetResponse],)
async def list_assets(connection = Depends(get_connection)):
    return db.fetch_assets(connection)
#当触发这个路由后会列出所有的asset

@router.get("/assets/{asset_id}",response_model=AssetResponse)
async def get_asset(asset_id:int,connection = Depends(get_connection)):
        asset = db.fetch_asset(connection,asset_id)
        if asset is None:
            raise HTTPException(status_code=404,detail="asset not found")
        return asset
#触发这个路由会返回目标asset_id的asset

@router.patch("/assets/{asset_id}",response_model=AssetResponse)
async def update_asset(asset_id:int,update:AssetUpdate ,connection=Depends(get_connection)):
    updates = update.model_dump(exclude_none=True,exclude_unset=True,mode="json")
    #这一步保留用户跟新的内容并且去除跟新内容为none的部分
    updated_asset = db.update_asset(connection,asset_id,updates)
    #这一步是在真正的更新新内容
    if updated_asset is None:
        raise HTTPException(status_code=404,detail="asset not found")
    return updated_asset
#当触发这个路由后会更新对应的asset


@router.delete("/assets/{asset_id}",status_code=204)
async def delete_asset(asset_id:int,connection=Depends(get_connection)):
      deleted = db.delete_asset(connection,asset_id)
      if not deleted :
          raise HTTPException(status_code=404,detail="asset not found")
      return None
#触发这个路由后删除对应的asset