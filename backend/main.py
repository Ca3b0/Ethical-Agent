"""
EthosAgent — FastAPI Backend
----------------------------
Endpoints:
  POST /api/run          - Run the full pipeline
  GET  /api/history      - Get memory history
  GET  /api/report       - Get latest report summary
  GET  /api/health       - Health check
  POST /api/executive    - Generate AI executive summary
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from agents.orchestrator import Orchestrator
from models.schemas import RunPipelineRequest, ReportSummary, MemoryEntry

# Global orchestrator instance (initialized at startup)
orchestrator: Orchestrator = None

# Cache the last pipeline run
last_pipeline_results = []
last_report: ReportSummary = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orchestrator
    orchestrator = Orchestrator()
    await orchestrator.initialize()
    print("[App] EthosAgent started ✓")
    yield
    print("[App] Shutting down")


app = FastAPI(
    title="EthosAgent API",
    description="Autonomous ethical content analysis and rewriting system",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok", "agent": "EthosAgent", "version": "1.0.0"}


@app.post("/api/run")
async def run_pipeline(request: RunPipelineRequest):
    """
    Trigger the full autonomous pipeline:
    Trend → Ethics → Content → Memory → Report
    """
    global last_pipeline_results, last_report

    try:
        results, report = await orchestrator.run_pipeline(request)
        last_pipeline_results = results
        last_report = report

        return {
            "success": True,
            "items_processed": len(results),
            "results": [r.model_dump() for r in results],
            "report": report.model_dump() if report else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/results")
async def get_last_results():
    """Return the most recent pipeline run results."""
    return {
        "results": [r.model_dump() for r in last_pipeline_results],
        "count": len(last_pipeline_results),
    }


@app.get("/api/history", response_model=list[MemoryEntry])
async def get_history(limit: int = 50):
    """Return persistent memory history."""
    return await orchestrator.memory_agent.get_history(limit=limit)


@app.get("/api/report")
async def get_report():
    """Return the latest report summary."""
    if not last_report:
        stats = await orchestrator.memory_agent.get_stats()
        return {
            "total_analyzed": stats["total"],
            "high_risk_count": stats["high_risk"],
            "avg_risk_score": stats["avg_score"],
            "top_flags": stats["top_flags"],
            "recent_rewrites": [],
        }
    return last_report.model_dump()


@app.post("/api/executive")
async def get_executive_summary():
    """Generate an AI executive summary of findings via Nemotron."""
    if not last_report:
        raise HTTPException(status_code=404, detail="No report available yet. Run the pipeline first.")
    summary = await orchestrator.report_agent.generate_executive_summary(last_report)
    return {"summary": summary}
