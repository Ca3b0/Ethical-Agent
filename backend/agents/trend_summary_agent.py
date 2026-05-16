"""
Trend Summary Agent
-------------------
Summarizes harmful patterns appearing across Reddit trends.
Answers: What narratives are spreading? What's the most toxic category today?
"""
import json
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from collections import Counter

load_dotenv()

client = AsyncOpenAI(
    api_key=os.getenv("NVIDIA_API_KEY"),
    base_url="https://integrate.api.nvidia.com/v1",
)

class TrendSummaryAgent:
    name = "TrendSummaryAgent"

    async def summarize(self, pipeline_results: list) -> dict:
        """
        Analyze all pipeline results and identify harmful narrative patterns.
        Returns a structured summary of what harmful content is trending.
        """
        if not pipeline_results:
            return {"summary": "No trends analyzed yet.", "patterns": [], "top_category": "N/A"}

        # Aggregate flags
        all_flags = []
        toxic_titles = []
        actions = []

        for r in pipeline_results:
            ethics = r.get("ethics", {})
            flags = ethics.get("flags", [])
            all_flags.extend(flags)
            score = ethics.get("risk_score", 0)
            action = r.get("action", "show")
            actions.append(action)

            if score >= 0.4:
                toxic_titles.append(r.get("trend", {}).get("title", ""))

        flag_counts = Counter(all_flags)
        action_counts = Counter(actions)
        top_flags = flag_counts.most_common(5)
        top_flag_names = [f[0] for f in top_flags]

        # Ask Nemotron for a narrative summary
        narrative_prompt = (
            f"You are analyzing {len(pipeline_results)} trending Reddit posts.\n"
            f"Most common harmful patterns detected: {', '.join(top_flag_names) if top_flag_names else 'none'}\n"
            f"Posts flagged as toxic: {len(toxic_titles)}\n"
            f"Sample toxic post titles:\n" +
            "\n".join(f"- {t}" for t in toxic_titles[:5]) +
            "\n\nIn 2-3 sentences, describe what harmful narratives or patterns are "
            "currently spreading on Reddit based on this data. Be factual and analytical, not alarmist."
        )

        try:
            response = await client.chat.completions.create(
                model="meta/llama-3.1-8b-instruct",
                messages=[{"role": "user", "content": narrative_prompt}],
                temperature=0.3,
                max_tokens=200,
            )
            narrative = response.choices[0].message.content.strip()
        except Exception as e:
            narrative = f"Pattern analysis unavailable: {e}"

        return {
            "summary": narrative,
            "patterns": [{"flag": f, "count": c} for f, c in top_flags],
            "top_category": top_flags[0][0] if top_flags else "none",
            "toxic_count": len(toxic_titles),
            "total_count": len(pipeline_results),
            "action_breakdown": dict(action_counts),
        }