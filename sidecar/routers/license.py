import logging
from fastapi import APIRouter
from pydantic import BaseModel

logger = logging.getLogger('sidecar.routers.license')

class LicenseActivateRequest(BaseModel):
    license_key: str

activated_key = "13a21d3a"

def build_license_state():
    return {
        "status": "VALID",
        "plan": "full",
        "message": "Bản quyền đã được kích hoạt vĩnh viễn.",
        "key": activated_key,
        "email": "owner@movierecap.tool"
    }

def create_license_router():
    router = APIRouter()
    
    @router.get("/api/license/status")
    async def get_license_status():
        return build_license_state()
        
    @router.post("/api/license/activate")
    async def activate_license(req: LicenseActivateRequest):
        global activated_key
        logger.info(f"Mock activation request received with key: {req.license_key}")
        activated_key = req.license_key
        return {"success": True, "license": build_license_state()}
        
    @router.post("/api/license/deactivate")
    async def deactivate_license():
        logger.info("Mock deactivation request received")
        return {"success": True}
        
    return router
