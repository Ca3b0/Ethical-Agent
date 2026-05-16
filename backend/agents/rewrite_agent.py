"""
Rewrite Agent
-------------
Takes a toxic Reddit post and generates a neutral, informative rewrite.
Rules:
  - Do not repeat slurs
  - Preserve the main discussion topic
  - Remove identity-based attacks
  - Use neutral, educational wording
  - Say "the post claims" or "the discussion suggests"
  - Flag when harmful generalizations were used
"""
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

client = AsyncOpenAI(
    api_key=os.getenv("NVIDIA_API_KEY"),
    base_url="https://integrate.api.nvidia.com/v1",
)

REWRITE_SYSTEM_PROMPT = """You are a neutral rewriting assistant.
Your job is to transform toxic, hateful, or biased online posts into neutral, 
factual, readable summaries so readers can understand the discussion without 
being exposed to hate speech or ragebait.

Rules you must follow:
- Do NOT repeat slurs, insults, or hate speech
- Do NOT amplify or validate hateful claims
- Preserve the core topic being discussed
- Remove all identity-based attacks and hostile generalizations
- Use neutral, educational, third-person wording
- Use phrases like "the post claims", "the discussion suggests", "some users argue"
- If the post uses harmful generalizations, explicitly note this
- Keep your rewrite concise — 2 to 4 sentences maximum

Return ONLY valid JSON:
{
  "rewrite": "<neutral 2-4 sentence summary>",
  "removed_elements": ["<what was removed, e.g. sexist generalization>"],
  "core_topic": "<the actual underlying topic being discussed, without the hate>",
  "note": "<optional one sentence flagging the nature of the original framing>"
}"""

class RewriteAgent:
    name = "RewriteAgent"

    async def rewrite(self, title: str, summary: str, flags: list[str]) -> dict:
        """Generate a neutral rewrite of a toxic post."""
        import json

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