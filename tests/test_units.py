import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Unit


async def test_list_units_empty(client: AsyncClient) -> None:
    response = await client.get("/units")
    assert response.status_code == 200
    assert response.json() == []


async def test_list_units_returns_all(client: AsyncClient, db: AsyncSession) -> None:
    db.add_all([Unit(slug="Peasant", race="Human"), Unit(slug="Grunt", race="Orc")])
    await db.commit()

    response = await client.get("/units")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    # Endpoint orders by slug alphabetically
    assert data[0]["slug"] == "Grunt"
    assert data[1]["slug"] == "Peasant"


async def test_list_units_response_shape(client: AsyncClient, db: AsyncSession) -> None:
    db.add(Unit(slug="Rifleman", display_name="Rifleman", race="Human"))
    await db.commit()

    response = await client.get("/units")
    assert response.status_code == 200
    item = response.json()[0]
    assert set(item.keys()) == {"id", "slug", "display_name", "race", "created_at"}
    assert item["slug"] == "Rifleman"
    assert item["display_name"] == "Rifleman"
    assert item["race"] == "Human"
    assert item["id"] > 0
    assert item["created_at"] is not None


async def test_list_units_nullable_display_name(
    client: AsyncClient, db: AsyncSession
) -> None:
    # display_name not set — should be null in response
    db.add(Unit(slug="Peon", race="Orc"))
    await db.commit()

    response = await client.get("/units")
    assert response.status_code == 200
    assert response.json()[0]["display_name"] is None


@pytest.mark.parametrize(
    "slug,race",
    [
        ("HeroArchMage", "Human"),
        ("HeroBladeMaster", "Orc"),
        ("HeroDeathKnight", "Undead"),
        ("HeroDemonHunter", "NightElf"),
    ],
)
async def test_list_units_multiple_races(
    client: AsyncClient, db: AsyncSession, slug: str, race: str
) -> None:
    db.add(Unit(slug=slug, race=race))
    await db.commit()

    response = await client.get("/units")
    assert response.status_code == 200
    assert any(u["slug"] == slug and u["race"] == race for u in response.json())


async def test_list_units_no_schema_returns_503(client: AsyncClient) -> None:
    # Simulate a database where migrations have never run (no tables exist).
    # The endpoint must return 503 with a clear JSON message instead of a raw 500.
    from unittest.mock import AsyncMock, patch

    from sqlalchemy.exc import ProgrammingError

    with patch(
        "sqlalchemy.ext.asyncio.AsyncSession.execute",
        new_callable=AsyncMock,
        side_effect=ProgrammingError("relation units does not exist", [], Exception()),
    ):
        response = await client.get("/units")

    assert response.status_code == 503
    assert "detail" in response.json()
