#!/usr/bin/env python
"""Populate the database with dummy WC3 units and sound files for local development.

Usage:
    python scripts/seed_db.py

The script connects using the same DATABASE_URL as the app (reads .env).
It is safe to run multiple times — existing rows are skipped via ON CONFLICT DO NOTHING.
"""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.config import settings
from app.models import Base, Race, SoundFile, SoundType, Unit

SEED_UNITS: list[dict] = [
    {"slug": "footman", "display_name": "Footman", "race": Race.human},
    {"slug": "knight", "display_name": "Knight", "race": Race.human},
    {"slug": "archmage", "display_name": "Archmage", "race": Race.human},
    {"slug": "grunt", "display_name": "Grunt", "race": Race.orc},
    {"slug": "blademaster", "display_name": "Blademaster", "race": Race.orc},
    {"slug": "far-seer", "display_name": "Far Seer", "race": Race.orc},
    {"slug": "archer", "display_name": "Archer", "race": Race.night_elf},
    {"slug": "demon-hunter", "display_name": "Demon Hunter", "race": Race.night_elf},
    {"slug": "ghoul", "display_name": "Ghoul", "race": Race.undead},
    {"slug": "lich", "display_name": "Lich", "race": Race.undead},
]

# (sound_type, sequence_number, transcript)
SOUND_TEMPLATES: list[tuple[SoundType, int | None, str]] = [
    (SoundType.what, 1, "Co?"),
    (SoundType.what, 2, "Ano?"),
    (SoundType.what, 3, "Slyším."),
    (SoundType.yes, 1, "Jak poroučíš."),
    (SoundType.yes, 2, "Rozumím."),
    (SoundType.attack, 1, "Za Lordaeron!"),
    (SoundType.pissed, 1, "Přestaneš na mě koukat?"),
    (SoundType.pissed, 2, "Mám pocit, že mě někdo sleduje."),
    (SoundType.ready, None, "Připraven."),
    (SoundType.death, None, None),
]


def _make_file_path(slug: str, sound_type: SoundType, seq: int | None) -> str:
    seq_part = f"_{seq:02d}" if seq is not None else ""
    return f"sounds/{slug}/{sound_type.value}{seq_part}.mp3"


async def seed() -> None:
    engine = create_async_engine(settings.database_url, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine, expire_on_commit=False) as session:
        inserted_units = 0
        inserted_sounds = 0

        for unit_data in SEED_UNITS:
            # Skip if slug already exists
            existing = await session.execute(
                text("SELECT id FROM units WHERE slug = :slug"),
                {"slug": unit_data["slug"]},
            )
            row = existing.fetchone()
            if row:
                unit_id: int = row[0]
            else:
                unit = Unit(
                    slug=unit_data["slug"],
                    display_name=unit_data["display_name"],
                    race=unit_data["race"],
                )
                session.add(unit)
                await session.flush()
                unit_id = unit.id
                inserted_units += 1

            for sound_type, seq, transcript in SOUND_TEMPLATES:
                file_path = _make_file_path(unit_data["slug"], sound_type, seq)
                existing_sf = await session.execute(
                    text("SELECT id FROM sound_files WHERE file_path = :fp"),
                    {"fp": file_path},
                )
                if existing_sf.fetchone():
                    continue

                sound = SoundFile(
                    unit_id=unit_id,
                    sound_type=sound_type,
                    sequence_number=seq,
                    language="cs",
                    transcript=transcript,
                    file_path=file_path,
                )
                session.add(sound)
                inserted_sounds += 1

        await session.commit()

    await engine.dispose()

    print(f"Done: {inserted_units} unit(s), {inserted_sounds} sound file(s) inserted.")


if __name__ == "__main__":
    asyncio.run(seed())
