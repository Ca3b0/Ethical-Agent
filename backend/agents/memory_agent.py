"""
Memory Agent
------------
Persists analysis results to SQLite for:
  - Historical trend memory
  - User preference tracking
  - Dashboard history view
Uses SQLAlchemy async with aiosqlite.
"""
import json
from datetime import datetime
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, select
from models.schemas import PipelineResult, MemoryEntry
import backend.config as config


engine = create_async_engine(config.DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class AnalysisRecord(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trend_id = Column(String(32), index=True)
    title = Column(String(512))
    source = Column(String(64))
    url = Column(String(1024))
    risk_score = Column(Float)
    flags = Column(Text)             # JSON list
    explanation = Column(Text)
    rewritten_title = Column(Text)
    caption = Column(Text)
    hashtags = Column(Text)          # JSON list
    script_hook = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class MemoryAgent:
    name = "MemoryAgent"

    async def init_db(self):
        """Create tables if they don't exist."""
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("[MemoryAgent] Database initialized")

    async def save_results(self, results: list[PipelineResult]):
        """Persist a batch of pipeline results."""
        async with AsyncSessionLocal() as session:
            for r in results:
                record = AnalysisRecord(
                    trend_id=r.trend.id,
                    title=r.trend.title,
                    source=r.trend.source,
                    url=r.trend.url,
                    risk_score=r.ethics.risk_score,
                    flags=json.dumps(r.ethics.flags),
                    explanation=r.ethics.explanation,
                    rewritten_title=r.content.rewritten_title,
                    caption=r.content.caption,
                    hashtags=json.dumps(r.content.hashtags),
                    script_hook=r.content.script_hook,
                )
                session.add(record)
            await session.commit()
        print(f"[MemoryAgent] Saved {len(results)} records")

    async def get_history(self, limit: int = 50) -> list[MemoryEntry]:
        """Retrieve recent analysis history."""
        async with AsyncSessionLocal() as session:
            stmt = select(AnalysisRecord).order_by(AnalysisRecord.created_at.desc()).limit(limit)
            result = await session.execute(stmt)
            records = result.scalars().all()

        entries = []
        for r in records:
            entries.append(MemoryEntry(
                id=r.id,
                trend_id=r.trend_id,
                title=r.title,
                risk_score=r.risk_score,
                flags=json.loads(r.flags or "[]"),
                rewritten_title=r.rewritten_title or "",
                created_at=r.created_at,
            ))
        return entries

    async def get_stats(self) -> dict:
        """Aggregate stats for the report agent."""
        async with AsyncSessionLocal() as session:
            stmt = select(AnalysisRecord)
            result = await session.execute(stmt)
            records = result.scalars().all()

        if not records:
            return {"total": 0, "high_risk": 0, "avg_score": 0.0, "top_flags": []}

        all_flags = []
        high_risk = 0
        total_score = 0.0

        for r in records:
            total_score += r.risk_score
            if r.risk_score >= config.ETHICS_RISK_THRESHOLD:
                high_risk += 1
            all_flags.extend(json.loads(r.flags or "[]"))

        flag_counts = {}
        for f in all_flags:
            flag_counts[f] = flag_counts.get(f, 0) + 1

        top_flags = sorted(flag_counts, key=flag_counts.get, reverse=True)[:5]

        return {
            "total": len(records),
            "high_risk": high_risk,
            "avg_score": round(total_score / len(records), 3),
            "top_flags": top_flags,
        }
