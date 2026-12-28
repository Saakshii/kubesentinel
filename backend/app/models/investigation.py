from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    issue_key: Mapped[str] = mapped_column(String(200), index=True)
    resource_kind: Mapped[str] = mapped_column(String(100))
    resource_name: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(50), default="completed")
    summary: Mapped[str] = mapped_column(Text)
    alert_id: Mapped[str] = mapped_column(String(300), default="unknown")
    investigation_mode: Mapped[str] = mapped_column(String(50), default="rules")
    result_json: Mapped[str] = mapped_column(Text, default="{}")
    simulated: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
