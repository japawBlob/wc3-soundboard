from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Unit
from app.schemas import UnitResponse

router = APIRouter(prefix="/units", tags=["units"])


@router.get("", response_model=list[UnitResponse])
async def list_units(db: AsyncSession = Depends(get_db)) -> list[Unit]:
    result = await db.execute(select(Unit).order_by(Unit.slug))
    return list(result.scalars().all())
