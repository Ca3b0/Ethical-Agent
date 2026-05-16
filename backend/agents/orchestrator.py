"""
Orchestrator — EquiFlow
------------------------
Full pipeline:
  1. TrendAgent      → fetch Reddit trends
  2. EthicsAgent     → toxicity scoring
  3. ActionAgent     → decide show/warn/summarize/rewrite/skip
  4. RewriteAgent    → neutral rewrite for flagged posts
  5. MemoryAgent     → persist results
  6. TrendSummaryAgent → pattern analysis across all trends
  7. ReportAgent     → build dashboard summary
"""
from models.schemas import PipelineResult, ReportSummary, RunPipelineRequest
from agents.trend_agent import TrendAgent
from agents.ethics_agent import EthicsAgent
from agents.content_agent import ContentAgent
from agents.memory_agent import MemoryAgent
from agents.report_agent import ReportAgent
from agents.rewrite_agent import RewriteAgent
from agents.action_agent import ActionAgent
from agents.preference_agent import PreferenceAgent
from agents.trend_summary_agent import TrendSummaryAgent


class Orchestrator:
    def __init__(self):
        self.trend_agent = TrendAgent()
        self.ethics_agent = EthicsAgent()
        self.content_agent = ContentAgent()
        self.memory_agent = MemoryAgent()
        self.report_agent = ReportAgent(self.memory_agent)
        self.rewrite_agent = RewriteAgent()
        self.action_agent = ActionAgent()
        self.preference_agent = PreferenceAgent()
        self.trend_summary_agent = TrendSummaryAgent()

    async def initialize(self):
        await self.memory_agent.init_db()
        await self.preference_agent.init_db()
        print("[Orchestrator] EquiFlow initialized ✓")

    async def run_pipeline(
        self, request: RunPipelineRequest
    ) -> tuple[list, dict, dict]:
        print(f"\n{'='*50}")
        print(f"[Orchestrator] EquiFlow pipeline starting")
        print(f"[Orchestrator] Sources: {request.sources} | Max: {request.max_items}")
        print(f"{'='*50}")

        # Step 1: Fetch trends (Reddit only for MVP)
        reddit_sources = [s for s in request.sources if s == "reddit"]
        if not reddit_sources:
            reddit_sources = ["reddit"]

        trends = await self.trend_agent.run(
            sources=reddit_sources,
            max_items=request.max_items,
        )
        if not trends:
            return [], None, None

        # Step 2: Ethics analysis
        ethics_results = await self.ethics_agent.analyze_batch(trends)

        # Step 3: Get user preferences
        user_prefs = await self.preference_agent.get_preferences()

        # Step 4: Action decisions
        action_inputs = [
            {
                "trend_id": e.trend_id,
                "risk_score": e.risk_score,
                "flags": e.flags,
            }
            for e in ethics_results
        ]
        action_results = self.action_agent.decide_batch(action_inputs, user_prefs)
        action_map = {a["trend_id"]: a for a in action_results}

        # Step 5: Rewrite toxic posts
        ethics_map = {e.trend_id: e for e in ethics_results}
        rewrite_map = {}
        for trend in trends:
            ethics = ethics_map.get(trend.id)
            action = action_map.get(trend.id, {}).get("action", "show")
            if action in ("rewrite", "summarize") and ethics:
                rewrite = await self.rewrite_agent.rewrite(
                    title=trend.title,
                    summary=trend.summary,
                    flags=ethics.flags,
                )
                rewrite_map[trend.id] = rewrite
                print(f"[Orchestrator] Rewritten: {trend.id}")

        # Step 6: Assemble full results
        full_results = []
        for trend in trends:
            ethics = ethics_map.get(trend.id)
            action_data = action_map.get(trend.id, {"action": "show", "reason": ""})
            rewrite = rewrite_map.get(trend.id)

            result = {
                "trend": trend.model_dump(),
                "ethics": ethics.model_dump() if ethics else {},
                "action": action_data.get("action", "show"),
                "action_reason": action_data.get("reason", ""),
                "rewrite": rewrite,
            }
            full_results.append(result)

        # Step 7: Save to memory
        pipeline_results_for_memory = []
        for r in full_results:
            from models.schemas import TrendItem, EthicsResult, ContentResult
            try:
                trend_obj = TrendItem(**r["trend"])
                ethics_obj = EthicsResult(**r["ethics"])
                content_obj = ContentResult(
                    trend_id=trend_obj.id,
                    original_title=trend_obj.title,
                    rewritten_title=r["rewrite"]["rewrite"] if r.get("rewrite") else trend_obj.title,
                    caption="",
                    hashtags=[],
                    script_hook="",
                )
                from models.schemas import PipelineResult
                pipeline_results_for_memory.append(PipelineResult(
                    trend=trend_obj,
                    ethics=ethics_obj,
                    content=content_obj,
                ))
            except Exception as e:
                print(f"[Orchestrator] Memory save error: {e}")

        await self.memory_agent.save_results(pipeline_results_for_memory)

        # Step 8: Trend summary
        trend_summary = await self.trend_summary_agent.summarize(full_results)

        # Step 9: Report
        report = await self.report_agent.build_report([])

        print(f"[Orchestrator] Pipeline complete. {len(full_results)} items processed.")
        return full_results, report, trend_summary