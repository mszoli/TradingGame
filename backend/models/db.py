from datetime import datetime
from sqlalchemy import Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base


class GameSession(Base):
    __tablename__ = "game_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(6), unique=True, index=True, nullable=False)
    admin_token: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="waiting")  # waiting | active | finished
    num_rounds: Mapped[int] = mapped_column(Integer, default=10)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    players: Mapped[list["PlayerRecord"]] = relationship("PlayerRecord", back_populates="game")
    rounds: Mapped[list["RoundRecord"]] = relationship("RoundRecord", back_populates="game")
    actions: Mapped[list["ActionRecord"]] = relationship("ActionRecord", back_populates="game")


class PlayerRecord(Base):
    __tablename__ = "player_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[int] = mapped_column(Integer, ForeignKey("game_sessions.id"), nullable=False)
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    final_value: Mapped[float] = mapped_column(Float, nullable=True)
    final_rank: Mapped[int] = mapped_column(Integer, nullable=True)

    game: Mapped["GameSession"] = relationship("GameSession", back_populates="players")


class RoundRecord(Base):
    __tablename__ = "round_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[int] = mapped_column(Integer, ForeignKey("game_sessions.id"), nullable=False)
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    price1: Mapped[float] = mapped_column(Float, nullable=False)
    price2: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    game: Mapped["GameSession"] = relationship("GameSession", back_populates="rounds")


class ActionRecord(Base):
    __tablename__ = "action_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    game_id: Mapped[int] = mapped_column(Integer, ForeignKey("game_sessions.id"), nullable=False)
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    player_username: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[int] = mapped_column(Integer, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    game: Mapped["GameSession"] = relationship("GameSession", back_populates="actions")
