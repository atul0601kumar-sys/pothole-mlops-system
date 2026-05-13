from fastapi import APIRouter

from app.model_loader import model_manager
from app.schemas import ModelInfoResponse
from fastapi import Depends
from app.services.auth_service import require_roles

router = APIRouter(prefix="/model", tags=["model"], dependencies=[Depends(require_roles("admin", "inspector", "viewer", "client"))])


@router.get("/info", response_model=ModelInfoResponse)
def model_info():
    return model_manager.get_info()
