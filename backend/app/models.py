"""ORM mapping of the tables created by sql/01_schema.sql (same names, same columns)."""
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Float, ForeignKey, Integer, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

BigInt = BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def aware(dt: datetime) -> datetime:
    """SQLite gives back naive datetimes; PostgreSQL gives timezone-aware ones."""
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class Base(DeclarativeBase):
    pass


class Route(Base):
    __tablename__ = "routes"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(Text, nullable=False)
    middle_name: Mapped[str] = mapped_column(Text, nullable=False, default="")
    family_name: Mapped[str] = mapped_column(Text, nullable=False)
    username: Mapped[str] = mapped_column(Text, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False)  # user | driver | admin
    status: Mapped[str] = mapped_column(Text, nullable=False)  # active | pending | rejected | suspended
    plate_number: Mapped[str | None] = mapped_column(Text)
    route_id: Mapped[int | None] = mapped_column(BigInt, ForeignKey("routes.id", ondelete="SET NULL"))
    favorite_route_id: Mapped[int | None] = mapped_column(BigInt, ForeignKey("routes.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class QueueEntry(Base):
    __tablename__ = "queue"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    route_id: Mapped[int] = mapped_column(BigInt, ForeignKey("routes.id", ondelete="CASCADE"), nullable=False)
    driver_id: Mapped[int] = mapped_column(BigInt, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(Text, nullable=False, default="waiting")  # waiting|served|left|removed
    position_at_join: Mapped[int] = mapped_column(Integer, nullable=False)
    queue_len_at_join: Mapped[int] = mapped_column(Integer, nullable=False)


class Spot(Base):
    __tablename__ = "spots"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    driver_id: Mapped[int] = mapped_column(BigInt, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    route_id: Mapped[int] = mapped_column(BigInt, ForeignKey("routes.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Otp(Base):
    __tablename__ = "otp"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)  # register | login | reset
    code_hash: Mapped[str] = mapped_column(Text, nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Log(Base):
    __tablename__ = "log"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class Sample(Base):
    __tablename__ = "samples"
    id: Mapped[int] = mapped_column(BigInt, primary_key=True, autoincrement=True)
    route_id: Mapped[int] = mapped_column(BigInt, ForeignKey("routes.id", ondelete="CASCADE"), nullable=False)
    hour: Mapped[int] = mapped_column(Integer, nullable=False)
    dow: Mapped[int] = mapped_column(Integer, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    queue_len: Mapped[int] = mapped_column(Integer, nullable=False)
    wait_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
