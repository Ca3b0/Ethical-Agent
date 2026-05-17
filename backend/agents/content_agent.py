import json
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from models.schemas import TrendItem, EthicsResult, ContentResult

load_dotenv()

REWRITE_PROMPT = """You are a content strategist. A trend has been flagged for brand safety issues.
Give the creator a safer angle and ready-to-post content.
Return ONLY valid JSON:
{
  "rewritten_title": "<safer angle on same trend>",
  "caption": "<2-3 sentence ready-to-post caption>",
  "hashtags": ["#tag1","#tag2","#tag3","#tag4","#tag5"],
  "script_hook": "<punchy opening line under 15 words>",
  "caption_variants": [],
  "platform_tips": "<one platform tip>"
}"""

OPTIMIZE_PROMPT = """You are a content strategist. This trend is clean — maximize reach.
Return ONLY valid JSON:
{
  "rewritten_title": "<optimized title>",
  "caption": "<2-3 sentence engaging caption>",
  "hashtags": ["#tag1","#tag2","#tag3","#tag4","#tag5"],
  "script_hook": "<punchy opening line under 15 words>",
  "caption_variants": [],
  "platform_tips": "<one platform tip>"
}"""

class ContentAgent:
    name = "ContentAgent"

    def _get_client(self):
        return AsyncOpenAI(
            api_key=os.getenv("NVIDIA_API_KEY"),
            base_url="https://integrate.api.nvidia.com/v1",
        )

    async def generate(self, item: TrendItem, ethics: EthicsResult) -> ContentResult:
        client = self._get_client()
        system_prompt = REWRITE_PROMPT if ethics.needs_rewrite else OPTIMIZE_PROMPT
        user_content = (
            f"Trend: {item.title}\n"
            f"Context: {item.summary[:200]}\n"
            f"Risks: {', '.join(ethics.flags) if ethics.flags else 'none'}\n"
            f"Why risky: {ethics.explanation}"
        )
        try:
            response = await client.chat.completions.create(
                model="meta/llama-3.1-8b-instruct",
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
                "hashtags": ["#trending"],
                "script_hook": item.title,
                "caption_variants": [],
                "platform_tips": "",
            }

        return ContentResult(
            trend_id=item.id,
            original_title=item.title,
            rewritten_title=data.get("rewritten_title", item.title),
            caption=data.get("caption", ""),
            hashtags=data.get("hashtags", []),
            script_hook=data.get("script_hook", ""),
            caption_variants=data.get("caption_variants", []),
            platform_tips=data.get("platform_tips", ""),
        )

    async def generate_batch(self, items: list[TrendItem], ethics_results: list[EthicsResult]) -> list[ContentResult]:
        results = []
        ethics_map = {e.trend_id: e for e in ethics_results}
        for item in items:
            ethics = ethics_map.get(item.id)
            if ethics:
                result = await self.generate(item, ethics)
                results.append(result)
                print(f"[ContentAgent] Generated for {item.id}")
        return results
