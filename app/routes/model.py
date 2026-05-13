from fastapi import APIRouter

from app.model_loader import model_manager
from app.schemas import ModelInfoResponse

router = APIRouter(prefix="/model", tags=["model"])


@router.get("/info", response_model=ModelInfoResponse)
def model_info():
    return model_manager.get_info()
