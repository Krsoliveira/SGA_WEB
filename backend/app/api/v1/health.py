from datetime import UTC, datetime

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["Infraestrutura"])


class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp_utc: datetime


@router.get("/health", response_model=HealthResponse, summary="Verificação de saúde da API")
def health_check() -> HealthResponse:
    """Retorna o estado operacional básico do serviço em UTC."""
    return HealthResponse(
        status="ok",
        service="sga-api",
        timestamp_utc=datetime.now(UTC),
    )
