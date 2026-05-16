"""
Content Generator Agent
-----------------------
For items flagged by the Ethics Agent, calls Nemotron to:
  - Rewrite titles with inclusive, accurate framing
  - Generate social media captions
  - Suggest hashtags
  - Write a short script hook (for video/reel)
"""
import json
from openai import AsyncOpenAI
from models.schemas import TrendItem, EthicsResult, ContentResult
import backend.config as config

client = AsyncOpenAI(
    api_key=config.NVIDIA_API_KEY,
    base_url=config.NVIDIA_BASE_URL,
)

CONTENT_SYSTEM_PROMPT = """You are an ethical content strategy agent.
Your job is to take content flagged for bias or manipulation and rewrite it to be:
- Accurate and fair
- Inclusive of all groups
- Engaging without being sensationalist
- Appropriate for social media

Return ONLY a valid JSON object (no markdown, no explanation) with this exact structure:
{
  "rewritten_title": "<improved title, same topic but without bias/ragebait>",
  "caption": "<2-3 sentence social media caption, engaging but ethical>",
  "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"],
  "script_hook": "<one punchy opening line for a short video/reel script>"
}
"""

PASSTHROUGH_SYSTEM_PROMPT = """You are an ethical content strategy agent.
This content is already clean and ethical. Generate optimized social content for it.

Return ONLY a valid JSON object (no markdown, no explanation) with this exact structure:
{
  "rewritten_title": "<same or slightly optimized title>",
  "caption": "<2-3 sentence social media caption>",
  "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"],
  "script_hook": "<one punchy opening line for a short video/reel script>"
}
"""

class ContentAgent:
    name = "ContentAgent"

    async def generate(
        self,
        item: TrendItem,
        ethics: EthicsResult,
    ) -> ContentResult:
        """Generate ethical rewrite and social content for a TrendItem."""
        system_prompt = CONTENT_SYSTEM_PROMPT if ethics.needs_rewrite else PASSTHROUGH_SYSTEM_PROMPT
        
        user_content = (
            f"Original title: {item.title}\n"
            f"Summary: {item.summary[:300]}\n"
            f"Issues detected: {', '.join(ethics.flags) if ethics.flags else 'none'}\n"
            f"Ethics explanation: {ethics.explanation}"
        )

        try:
            response = await client.chat.completions.create(
                model=config.NEMOTRON_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.7,
                max_tokens=500,
            )
            raw = response.choices[0].message.content.strip()

            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]

            data = json.loads(raw)

        except Exception as e:
            print(f"[ContentAgent] Error for {item.id}: {e}")
            data = {
                "rewritten_title": item.title,
                "caption": item.summary[:200],
                "hashtags": ["#trending", "#content"],
                "script_hook": item.title,
            }

        return ContentResult(
            trend_id=item.id,
            original_title=item.title,
            rewritten_title=data.get("rewritten_title", item.title),
            caption=data.get("caption", ""),
            hashtags=data.get("hashtags", []),
            script_hook=data.get("script_hook", ""),
        )

    async def generate_batch(
        self,
        items: list[TrendItem],
        ethics_results: list[EthicsResult],
    ) -> list[ContentResult]:
        results = []
        ethics_map = {e.trend_id: e for e in ethics_results}
        for item in items:
            ethics = ethics_map.get(item.id)
            if ethics:
                result = await self.generate(item, ethics)
                results.append(result)
                print(f"[ContentAgent] Generated content for {item.id}")
        return results
