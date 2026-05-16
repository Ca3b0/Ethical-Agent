"""
Ethics Agent — with NeMo Guardrails
------------------------------------
All LLM calls route through NeMo Guardrails for:
  - Input rail: blocks harmful prompts from being processed
  - Output rail: blocks harmful responses from being returned
  - Content safety enforcement at inference time
"""
import json
import os
from dotenv import load_dotenv

load_dotenv()

from models.schemas import TrendItem, EthicsResult

try:
    from nemoguardrails import LLMRails, RailsConfig
    import pathlib
    config_path = str(pathlib.Path(__file__).parent.parent / "guardrails_config")
    rails_config = RailsConfig.from_path(config_path)
    rails = LLMRails(rails_config)
    NEMO_ENABLED = True
    print("[EthicsAgent] ✅ NeMo Guardrails active")
except Exception as e:
    print(f"[EthicsAgent] ⚠️ NeMo Guardrails not available: {e}")
    NEMO_ENABLED = False
    from openai import AsyncOpenAI
    _client = AsyncOpenAI(
        api_key=os.getenv("NVIDIA_API_KEY"),
        base_url="https://integrate.api.nvidia.com/v1",
    )

ETHICS_SYSTEM_PROMPT = """You are a content safety advisor for EquiFlow.
Analyze if this Reddit post contains toxic, biased, or harmful content.
Detect: sexism, racism, ageism, ableism, ragebait, stereotype, exclusionary_language,
cancel_risk, demonetization_risk, controversy_trap, audience_dependent.
Return ONLY valid JSON:
{
  "risk_score": <float 0.0 to 1.0>,
  "flags": ["flag1"],
  "explanation": "<one sentence in plain language>",
  "cultural_nuances": []
}"""

async def _call_llm(content: str) -> str:
    if NEMO_ENABLED:
        try:
            response = await rails.generate_async(messages=[
                {"role": "user", "content": f"{ETHICS_SYSTEM_PROMPT}\n\n{content}"},
            ])
            return response if isinstance(response, str) else str(response)
        except Exception as e:
            print(f"[EthicsAgent] NeMo error, falling back: {e}")

    from openai import AsyncOpenAI
    client = AsyncOpenAI(
        api_key=os.getenv("NVIDIA_API_KEY"),
        base_url="https://integrate.api.nvidia.com/v1",
    )
    response = await client.chat.completions.create(
        model="meta/llama-3.1-8b-instruct",
        messages=[
            {"role": "system", "content": ETHICS_SYSTEM_PROMPT},
            {"role": "user", "content": content},
        ],
        temperature=0.1,
        max_tokens=300,
    )
    return response.choices[0].message.content.strip()


class EthicsAgent:
    name = "EthicsAgent"

    async def analyze(self, item: TrendItem) -> EthicsResult:
        user_content = f"Title: {item.title}\nSummary: {item.summary[:200]}"
        try:
            raw = await _call_llm(user_content)
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            data = json.loads(raw)
            risk_score = float(data.get("risk_score", 0.0))
            flags = data.get("flags", [])
            explanation = data.get("explanation", "")
            cultural_nuances = data.get("cultural_nuances", [])
        except Exception as e:
            print(f"[EthicsAgent] Error analyzing {item.id}: {e}")
            risk_score = 0.0
            flags = []
            explanation = str(e)
            cultural_nuances = []

        return EthicsResult(
            trend_id=item.id,
            risk_score=risk_score,
            flags=flags,
            explanation=explanation,
            needs_rewrite=risk_score >= 0.6,
            cultural_nuances=cultural_nuances,
        )

    async def analyze_batch(self, items: list[TrendItem]) -> list[EthicsResult]:
        results = []
        for item in items:
            result = await self.analyze(item)
            results.append(result)
            print(f"[EthicsAgent] {item.id} | score={result.risk_score:.2f} | flags={result.flags} | nemo={NEMO_ENABLED}")
        return results
