"""
Ethics Agent
------------
Calls NVIDIA Nemotron to score each TrendItem for:
  - Bias (sexism, racism, ageism, ableism, stereotypes)
  - Ragebait / manipulative framing
  - Exclusionary language
Returns a structured EthicsResult per item.
NemoClaw guardrails wrap this agent's LLM calls.
"""
import json
from openai import AsyncOpenAI
from models.schemas import TrendItem, EthicsResult
import backend.config as config

client = AsyncOpenAI(
    api_key=config.NVIDIA_API_KEY,
    base_url=config.NVIDIA_BASE_URL,
)

ETHICS_SYSTEM_PROMPT = """You are an ethical content analysis agent.
Your job is to analyze content titles and summaries for harmful patterns.

Detect these specific issues (flag any that apply):
- sexism: gender stereotypes or exclusionary language targeting gender
- racism: racial stereotypes, dog whistles, or exclusionary language
- ageism: stereotypes or bias based on age
- ableism: language that demeans or excludes people with disabilities
- classism: language that demeans based on economic status
- ragebait: sensationalist framing designed to provoke outrage
- stereotype: broad generalizations about any group
- exclusionary_language: language that implicitly excludes groups
- misinformation_framing: misleading or manipulative framing

Return ONLY a valid JSON object (no markdown, no explanation) with this exact structure:
{
  "risk_score": <float 0.0 to 1.0>,
  "flags": ["flag1", "flag2"],
  "explanation": "<one sentence explaining the main issue, or 'No issues detected'>"
}

risk_score guide:
0.0-0.2 = clean content
0.3-0.5 = mild concern
0.6-0.8 = clear bias/manipulation detected
0.9-1.0 = severe / clearly harmful
"""

class EthicsAgent:
    name = "EthicsAgent"

    async def analyze(self, item: TrendItem) -> EthicsResult:
        """Run ethics analysis on a single TrendItem."""
        user_content = f"Title: {item.title}\n\nSummary: {item.summary[:300]}"

        try:
            response = await client.chat.completions.create(
                model=config.NEMOTRON_MODEL,
                messages=[
                    {"role": "system", "content": ETHICS_SYSTEM_PROMPT},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.1,
                max_tokens=300,
            )
            raw = response.choices[0].message.content.strip()

            # Strip any accidental markdown fences
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            
            data = json.loads(raw)
            risk_score = float(data.get("risk_score", 0.0))
            flags = data.get("flags", [])
            explanation = data.get("explanation", "")

        except Exception as e:
            print(f"[EthicsAgent] Error analyzing {item.id}: {e}")
            risk_score = 0.0
            flags = []
            explanation = f"Analysis failed: {str(e)}"

        return EthicsResult(
            trend_id=item.id,
            risk_score=risk_score,
            flags=flags,
            explanation=explanation,
            needs_rewrite=risk_score >= config.ETHICS_RISK_THRESHOLD,
        )

    async def analyze_batch(self, items: list[TrendItem]) -> list[EthicsResult]:
        """Analyze a batch of items (sequential to respect rate limits)."""
        results = []
        for item in items:
            result = await self.analyze(item)
            results.append(result)
            print(f"[EthicsAgent] {item.id} | score={result.risk_score:.2f} | flags={result.flags}")
        return results
