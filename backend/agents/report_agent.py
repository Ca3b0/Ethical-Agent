import os
from datetime import datetime
from dotenv import load_dotenv
from openai import AsyncOpenAI
from models.schemas import ReportSummary, ContentResult
from agents.memory_agent import MemoryAgent

load_dotenv()

class ReportAgent:
    name = "ReportAgent"

    def __init__(self, memory_agent: MemoryAgent):
        self.memory = memory_agent

    def _get_client(self):
        return AsyncOpenAI(
            api_key=os.getenv("NVIDIA_API_KEY"),
            base_url="https://integrate.api.nvidia.com/v1",
        )

    async def build_report(self, recent_content: list[ContentResult]) -> ReportSummary:
        stats = await self.memory.get_stats()
        return ReportSummary(
            total_analyzed=stats["total"],
            high_risk_count=stats["high_risk"],
            top_flags=stats["top_flags"],
            avg_risk_score=stats["avg_score"],
            recent_rewrites=recent_content[:5],
            generated_at=datetime.utcnow(),
        )

    async def generate_executive_summary(self, report: ReportSummary) -> str:
        client = self._get_client()
        prompt = (
            f"You analyzed {report.total_analyzed} Reddit posts.\n"
            f"High-risk posts: {report.high_risk_count}\n"
            f"Average risk score: {report.avg_risk_score:.2f}\n"
            f"Most common issues: {', '.join(report.top_flags)}\n\n"
            "Write a 3-4 sentence executive summary of these content safety findings. Be direct and constructive."
        )
        try:
            response = await client.chat.completions.create(
                model="meta/llama-3.1-8b-instruct",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_tokens=200,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Summary generation failed: {e}"
