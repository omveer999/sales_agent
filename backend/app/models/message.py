import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Text, ForeignKey, CHAR, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id: Mapped[str] = mapped_column(CHAR(36), ForeignKey("campaigns.id"), index=True)
    lead_id: Mapped[str] = mapped_column(CHAR(36), ForeignKey("leads.id"), index=True)
    channel: Mapped[str] = mapped_column(String(50), default="email")  # email, linkedin, whatsapp
    content: Mapped[str] = mapped_column(Text)
    reply: Mapped[str | None] = mapped_column(Text, nullable=True)
    reply_status: Mapped[str | None] = mapped_column(String(50), nullable=True)  # interested, maybe, no, question
    sent_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    replied_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Relationships
    campaign = relationship("Campaign", back_populates="messages")
    lead = relationship("Lead", back_populates="messages")
