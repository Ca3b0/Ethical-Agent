"""
Preference Agent
----------------
Learns from user feedback and updates preferences in memory.
Feedback types:
  - dislike:       User found content harmful
  - skip:          User never wants to see this type
  - useful:        User found the rewrite helpful
  - not_harmful:   User thinks the flag was wrong
  - show_more:     User wants more like this
"""
import json
import os
from datetime import datetime
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import Column, Integer, String, Text, DateTime, select

DATABASE_URL = "sqlite+aiosqlite:///./db/memory.db"
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class UserFeedback(Base):
    __tablename__ = "user_feedback"
    id = Column(Integer, primary_key=True, autoincrement=True)
    trend_id = Column(String(32), index=True)
    feedback_type = Column(String(32))   # dislike, skip, useful, not_harmful, show_more
    flags = Column(Text)                 # JSON list of flags that were present
    created_at = Column(DateTime, default=datetime.utcnow)

class UserPreferences(Base):
    __tablename__ = "user_preferences"
    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(64), unique=True)
    value = Column(Text)                 # JSON
    updated_at = Column(DateTime, default=datetime.utcnow)


class PreferenceAgent:
    name = "PreferenceAgent"

    async def init_db(self, engine_ref=None):
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def record_feedback(
        self,
        trend_id: str,
        feedback_type: str,
        flags: list[str],
    ):
        """Record user feedback for a specific trend."""
        async with AsyncSessionLocal() as session:
            fb = UserFeedback(
                trend_id=trend_id,
                feedback_type=feedback_type,
                flags=json.dumps(flags),
            )
            session.add(fb)
            await session.commit()

        # Update aggregate preferences
        await self._update_preferences(feedback_type, flags)
        print(f"[PreferenceAgent] Feedback recorded: {feedback_type} for {trend_id}")

    async def _update_preferences(self, feedback_type: str, flags: list[str]):
        """Update aggregate user preferences based on feedback."""
        prefs = await self.get_preferences()

        if feedback_type == "skip":
            skip_flags = set(prefs.get("always_skip_flags", []))
            skip_flags.update(flags)
            prefs["always_skip_flags"] = list(skip_flags)

        elif feedback_type == "not_harmful":
            # Remove these flags from skip list if present
            skip_flags = set(prefs.get("always_skip_flags", []))
            skip_flags -= set(flags)
            prefs["always_skip_flags"] = list(skip_flags)

        elif feedback_type == "useful":
            prefs["rewrite_count"] = prefs.get("rewrite_count", 0) + 1

        elif feedback_type == "dislike":
            prefs["dislike_count"] = prefs.get("dislike_count", 0) + 1

        await self._save_preferences(prefs)

    async def get_preferences(self) -> dict:
        """Get current user preferences."""
        async with AsyncSessionLocal() as session:
            stmt = select(UserPreferences).where(UserPreferences.key == "main")
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            if row:
                return json.loads(row.value)
            return {
                "always_skip_flags": [],
                "always_rewrite": False,
                "rewrite_count": 0,
                "dislike_count": 0,
            }

    async def _save_preferences(self, prefs: dict):
        async with AsyncSessionLocal() as session:
            stmt = select(UserPreferences).where(UserPreferences.key == "main")
            result = await session.execute(stmt)
            row = result.scalar_one_or_none()
            if row:
                row.value = json.dumps(prefs)
                row.updated_at = datetime.utcnow()
            else:
                session.add(UserPreferences(key="main", value=json.dumps(prefs)))
            await session.commit()