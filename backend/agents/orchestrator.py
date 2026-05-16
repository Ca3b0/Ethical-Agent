"""
Orchestrator
------------
Coordinates all agents in the correct sequence:
  1. TrendAgent  → fetch live content
  2. EthicsAgent → score each item
  3. ContentAgent → rewrite flagged items
  4. MemoryAgent  → persist results
  5. ReportAgent  → build summary

This is the core autonomous workflow.
"""
from models.schemas import PipelineResult, ReportSummary, RunPipelineRequest
from agents.trend_agent import TrendAgent
from agents.ethics_agent import EthicsAgent
from agents.content_agent import ContentAgent
from agents.memory_agent import MemoryAgent
from agents.report_agent import ReportAgent


class Orchestrator:
    def __init__(self):
        self.trend_agent = TrendAgent()
        self.ethics_agent = EthicsAgent()
        self.content_agent = ContentAgent()
        self.memory_agent = MemoryAgent()
        self.report_agent = ReportAgent(self.memory_agent)

    async def initialize(self):
        """Called on app startup — init DB etc."""
        await self.memory_agent.init_db()

    async def run_pipeline(
        self, request: RunPipelineRequest
    ) -> tuple[list[PipelineResult], ReportSummary]:
        """
        Full autonomous pipeline run.
        Returns list of PipelineResults and a ReportSummary.
        """
        print(f"\n{'='*50}")
        print(f"[Orchestrator] Starting pipeline run")
        print(f"[Orchestrator] Sources: {request.sources} | Max: {request.max_items}")
        print(f"{'='*50}")

        # Step 1: Fetch trends
        trends = await self.trend_agent.run(
            sources=request.sources,
            max_items=request.max_items,
        )
        if not trends:
            print("[Orchestrator] No trends fetched, aborting")
            return [], None

        # Step 2: Ethics analysis
        ethics_results = await self.ethics_agent.analyze_batch(trends)

        # Step 3: Content generation
        content_results = await self.content_agent.generate_batch(trends, ethics_results)

        # Step 4: Assemble PipelineResults
        ethics_map = {e.trend_id: e for e in ethics_results}
        content_map = {c.trend_id: c for c in content_results}

        pipeline_results = []
        for trend in trends:
            ethics = ethics_map.get(trend.id)
            content = content_map.get(trend.id)
            if ethics and content:
                pipeline_results.append(PipelineResult(
                    trend=trend,
                    ethics=ethics,
                    content=content,
                ))

        # Step 5: Persist to memory
        await self.memory_agent.save_results(pipeline_results)

        # Step 6: Build report
        report = await self.report_agent.build_report(content_results)

        print(f"[Orchestrator] Pipeline complete. {len(pipeline_results)} items processed.")
        return pipeline_results, report
