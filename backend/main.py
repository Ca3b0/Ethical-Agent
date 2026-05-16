"""
EquiFlow — FastAPI Backend
--------------------------
Autonomous ethical Reddit trend agent.
Detects toxicity, decides actions, rewrites harmful posts neutrally.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

from agents.orchestrator import Orchestrator
from models.schemas import RunPipelineRequest, MemoryEntry

orchestrator: Orchestrator = None
last_results = []
last_report = None
last_trend_summary = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator
    orchestrator = Orchestrator()
    await orchestrator.initialize()
    print("[App] EquiFlow started ✓")
    yield


app = FastAPI(
    title="EquiFlow API",
    description="Autonomous ethical Reddit trend agent",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok", "agent": "EquiFlow", "version": "2.0.0"}


@app.post("/api/run")
async def run_pipeline(request: RunPipelineRequest):
    global last_results, last_report, last_trend_summary
    try:
        results, report, trend_summary = await orchestrator.run_pipeline(request)
        last_results = results
        last_report = report
        last_trend_summary = trend_summary
        return {
            "success": True,
            "items_processed": len(results),
            "results": results,
            "report": report.model_dump() if report else None,
            "trend_summary": trend_summary,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/results")
async def get_results():
    return {
        "results": last_results,
        "count": len(last_results),
        "trend_summary": last_trend_summary,
    }


@app.get("/api/history")
async def get_history(limit: int = 50):
    return await orchestrator.memory_agent.get_history(limit=limit)


@app.get("/api/report")
async def get_report():
    if not last_report:
        stats = await orchestrator.memory_agent.get_stats()
        return stats
    return last_report.model_dump()


@app.get("/api/trend-summary")
async def get_trend_summary():
    if not last_trend_summary:
        return {"summary": "No analysis run yet.", "patterns": [], "top_category": "N/A"}
    return last_trend_summary


# ── Feedback endpoint ──────────────────────────────────────────────────────────
class FeedbackRequest(BaseModel):
    trend_id: str
    feedback_type: str   # dislike, skip, useful, not_harmful, show_more
    flags: list[str] = []

@app.post("/api/feedback")
async def submit_feedback(request: FeedbackRequest):
    """Record user feedback and update preference memory."""
    valid = {"dislike", "skip", "useful", "not_harmful", "show_more"}
    if request.feedback_type not in valid:
        raise HTTPException(status_code=400, detail=f"feedback_type must be one of {valid}")
    await orchestrator.preference_agent.record_feedback(
        trend_id=request.trend_id,
        feedback_type=request.feedback_type,
        flags=request.flags,
    )
    return {"success": True, "message": "Feedback recorded. Preferences updated."}


@app.get("/api/preferences")
async def get_preferences():
    """Get current user preference memory."""
    return await orchestrator.preference_agent.get_preferences()


# ── Manual content check ───────────────────────────────────────────────────────
class ManualCheckRequest(BaseModel):
    content: str
    content_type: str = "post"

@app.post("/api/check")
async def manual_check(request: ManualCheckRequest):
    """Check any user-submitted content for toxicity and get a neutral rewrite."""
    import json, os
    from dotenv import load_dotenv
    from openai import AsyncOpenAI

    load_dotenv()
    client = AsyncOpenAI(
        api_key=os.getenv("NVIDIA_API_KEY"),
        base_url="https://integrate.api.nvidia.com/v1",
    )

    system_prompt = """You are a content safety and neutral rewriting assistant.
Analyze the submitted content for toxicity, bias, and harmful framing.
Then provide a neutral rewrite.

Return ONLY valid JSON:
{
  "risk_score": <float 0.0 to 1.0>,
  "verdict": "<Safe | Mild Concerns | Harmful | Severely Harmful>",
  "flags": ["flag1", "flag2"],
  "explanation": "<2-3 sentences explaining issues found>",
  "specific_issues": ["<exact problematic phrase>"],
  "misinformation_flags": ["<unverified claim>"],
  "cultural_nuances": [],
  "rewritten": "<neutral 2-4 sentence rewrite preserving the core topic>"
}"""

    try:
        response = await client.chat.completions.create(
            model="meta/llama-3.1-8b-instruct",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Content type: {request.content_type}\n\nContent:\n{request.content}"},
            ],
            temperature=0.1,
            max_tokens=800,
        )
        raw = response.choices[0].message.content.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Executive summary ──────────────────────────────────────────────────────────
@app.post("/api/executive")
async def get_executive_summary():
    if not last_report:
        raise HTTPException(status_code=404, detail="Run the pipeline first.")
    summary = await orchestrator.report_agent.generate_executive_summary(last_report)
    return {"summary": summary}