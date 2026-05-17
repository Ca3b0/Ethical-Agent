import json
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

REWRITE_SYSTEM_PROMPT = """You are a neutral rewriting assistant.
Transform toxic or biased posts into neutral, factual, readable summaries.

Rules:
- Do NOT repeat slurs or hate speech
- Preserve the core topic being discussed
- Remove identity-based attacks and hostile generalizations
- Use neutral third-person wording
- Use phrases like "the post claims", "the discussion suggests"
- Keep rewrite to 2-4 sentences

Return ONLY valid JSON:
{
  "rewrite": "<neutral 2-4 sentence summary>",
  "removed_elements": ["<what was removed>"],
  "core_topic": "<the actual underlying topic>",
  "note": "<optional one sentence flagging the original framing>"
}"""

class RewriteAgent:
    name = "RewriteAgent"

    def _get_client(self):
        return AsyncOpenAI(
            api_key=os.getenv("NVIDIA_API_KEY"),
            base_url="https://integrate.api.nvidia.com/v1",
        )

    async def rewrite(self, title: str, summary: str, flags: list) -> dict:
        client = self._get_client()
        user_content = (
            f"Original post title: {title}\n"
            f"Post content: {summary[:400]}\n"
            f"Harmful elements detected: {', '.join(flags) if flags else 'general toxicity'}"
        )
        try:
            response = await client.chat.completions.create(
                model="meta/llama-3.1-8b-instruct",
                messages=[
                    {"role": "system", "content": REWRITE_SYSTEM_PROMPT},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.3,
                max_tokens=400,
            )
            raw = response.choices[0].message.content.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            return json.loads(raw)
        except Exception as e:
            print(f"[RewriteAgent] Error: {e}")
            return {
                "rewrite": f"This post discusses {title.lower()}. The original wording contained harmful language that has been removed.",
                "removed_elements": flags,
                "core_topic": title,
                "note": "Automatic rewrite failed — manual review recommended.",
            }
