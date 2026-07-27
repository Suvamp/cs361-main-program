"""ORM models for the persistence stories (Save route / Route timing)."""
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import DateTime, Float, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class SavedRoute(Base):
    __tablename__ = "saved_routes"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    origin_name: Mapped[str] = mapped_column(String(300))
    origin_lat: Mapped[float] = mapped_column(Float)
    origin_lon: Mapped[float] = mapped_column(Float)
    destination_name: Mapped[str] = mapped_column(String(300))
    destination_lat: Mapped[float] = mapped_column(Float)
    destination_lon: Mapped[float] = mapped_column(Float)
    distance_km: Mapped[float] = mapped_column(Float)
    duration_min: Mapped[float] = mapped_column(Float)
    geom = mapped_column(Geometry(geometry_type="LINESTRING", srid=4326))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    timings: Mapped[list["RouteTiming"]] = relationship(
        back_populates="route", cascade="all, delete-orphan"
    )


class RouteTiming(Base):
    __tablename__ = "route_timings"

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[int] = mapped_column(
        ForeignKey("saved_routes.id", ondelete="CASCADE")
    )
    duration_min: Mapped[float] = mapped_column(Float)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    route: Mapped[SavedRoute] = relationship(back_populates="timings")
