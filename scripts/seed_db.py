#!/usr/bin/env python
"""Populate the database from the test-data/Work directory tree.

Directory layout expected:
    <data_dir>/Units/<Race>/<UnitName>/<UnitName><SoundType>[<N>].wav

Usage:
    python scripts/seed_db.py
    python scripts/seed_db.py --data-dir /path/to/Work

The script connects using the same DATABASE_URL as the app (reads .env).
It is idempotent — existing rows are skipped.
"""

import argparse
import asyncio
import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.config import settings
from app.models import Race, SoundFile, SoundType, Unit

# Map directory name → Race enum value
_RACE_MAP: dict[str, Race] = {
    "Human": Race.human,
    "Orc": Race.orc,
    "NightElf": Race.night_elf,
    "Undead": Race.undead,
    "Creeps": Race.creeps,
    "Critters": Race.critters,
    "Demon": Race.demon,
    "Naga": Race.naga,
}

# Sort longest first so "YesAttack" matches before "Yes", "DeathExplode" before "Death"
_SOUND_TYPE_NAMES = sorted(
    [st.value for st in SoundType],
    key=len,
    reverse=True,
)
_FILENAME_RE = re.compile(
    r"(" + "|".join(re.escape(s) for s in _SOUND_TYPE_NAMES) + r")(\d+)?$",
    re.IGNORECASE,
)

# Map lowercase SoundType value → SoundType enum member
_SOUND_TYPE_LOOKUP: dict[str, SoundType] = {st.value.lower(): st for st in SoundType}


def _parse_filename(stem: str) -> tuple[SoundType, int | None] | None:
    """Return (SoundType, sequence_number) parsed from a wav filename stem, or None."""
    m = _FILENAME_RE.search(stem)
    if not m:
        return None
    sound_type = _SOUND_TYPE_LOOKUP[m.group(1).lower()]
    seq = int(m.group(2)) if m.group(2) else None
    return sound_type, seq


async def seed(data_dir: Path) -> None:
    units_root = data_dir / "Units"
    if not units_root.is_dir():
        raise SystemExit(f"Units directory not found: {units_root}")

    engine = create_async_engine(settings.database_url, echo=False)

    inserted_units = 0
    inserted_sounds = 0
    skipped_files: list[str] = []

    async with AsyncSession(engine, expire_on_commit=False) as session:
        for race_dir in sorted(units_root.iterdir()):
            if not race_dir.is_dir():
                continue
            race = _RACE_MAP.get(race_dir.name)
            if race is None:
                print(f"  Warning: unknown race directory '{race_dir.name}', skipping")
                continue

            for unit_dir in sorted(race_dir.iterdir()):
                if not unit_dir.is_dir():
                    continue

                slug = unit_dir.name

                # Get or create the Unit
                result = await session.execute(select(Unit).where(Unit.slug == slug))
                unit = result.scalar_one_or_none()
                if unit is None:
                    unit = Unit(slug=slug, display_name=slug, race=race)
                    session.add(unit)
                    await session.flush()
                    inserted_units += 1
                    print(f"  + Unit: {slug} ({race})")

                for wav_file in sorted(unit_dir.glob("*.wav")):
                    parsed = _parse_filename(wav_file.stem)
                    if parsed is None:
                        skipped_files.append(str(wav_file.relative_to(data_dir)))
                        continue
                    sound_type, seq = parsed

                    # Use a path relative to data_dir so it stays portable
                    file_path = str(wav_file.relative_to(data_dir))

                    existing = await session.execute(
                        select(SoundFile).where(SoundFile.file_path == file_path)
                    )
                    if existing.scalar_one_or_none() is not None:
                        continue

                    sound_file = SoundFile(
                        unit_id=unit.id,
                        sound_type=sound_type,
                        sequence_number=seq,
                        language="cs",
                        transcript=None,
                        file_path=file_path,
                    )
                    session.add(sound_file)
                    inserted_sounds += 1

        await session.commit()

    await engine.dispose()

    if skipped_files:
        print("Skipped (could not parse sound type):")
        for f in skipped_files:
            print(f"  {f}")

    print(f"Done: {inserted_units} unit(s), {inserted_sounds} sound file(s) inserted.")


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    default_data_dir = repo_root / "test-data" / "Work"

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=default_data_dir,
        help=f"Path to the Work directory (default: {default_data_dir})",
    )
    args = parser.parse_args()
    asyncio.run(seed(args.data_dir))


if __name__ == "__main__":
    main()
