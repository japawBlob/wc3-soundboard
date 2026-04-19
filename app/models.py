import enum
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


# Stored as VARCHAR so adding new values only requires updating the Python
# enum and generating a simple Alembic migration — no ALTER TYPE involved.
# Plan: once the schema is stable, do a single cut-over to native PG ENUMs.
class Race(enum.StrEnum):
    human = "Human"
    orc = "Orc"
    night_elf = "NightElf"
    undead = "Undead"
    creeps = "Creeps"
    critters = "Critters"
    demon = "Demon"
    naga = "Naga"
    other = "Other"


class SoundType(enum.StrEnum):
    attack = "Attack"
    death = "Death"
    death_explode = "DeathExplode"
    pissed = "Pissed"
    ready = "Ready"
    warcry = "Warcry"
    what = "What"
    yes = "Yes"
    yes_attack = "YesAttack"


class Unit(Base):
    __tablename__ = "units"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(256), nullable=True)
    race: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    sound_files: Mapped[list["SoundFile"]] = relationship(
        back_populates="unit", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Unit slug={self.slug!r} race={self.race!r}>"


class SoundFile(Base):
    __tablename__ = "sound_files"
    __table_args__ = (
        UniqueConstraint(
            "unit_id",
            "sound_type",
            "sequence_number",
            "language",
            name="uq_sound_files_unit_type_seq_lang",
        ),
        UniqueConstraint("file_path", name="uq_sound_files_file_path"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), nullable=False)
    sound_type: Mapped[str] = mapped_column(String(32), nullable=False)
    sequence_number: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    # ISO 639-1 language code. Defaults to Czech — the source dataset language.
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="cs")
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    unit: Mapped["Unit"] = relationship(back_populates="sound_files")

    def __repr__(self) -> str:
        return (
            f"<SoundFile unit_id={self.unit_id} type={self.sound_type!r}"
            f" seq={self.sequence_number} lang={self.language!r}>"
        )
