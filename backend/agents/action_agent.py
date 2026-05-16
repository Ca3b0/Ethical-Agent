"""
Action Agent
------------
Decides what to do with each post based on toxicity score,
trend category, and user preferences.

Actions:
  - show:      Clean content, display as-is
  - warn:      Mild concern, show with a warning label
  - summarize: Moderately toxic, show neutral summary only
  - rewrite:   Clearly toxic, replace with neutral rewrite
  - skip:      Severely harmful, do not show at all
"""

THRESHOLDS = {
    "show":      (0.0,  0.2),
    "warn":      (0.2,  0.4),
    "summarize": (0.4,  0.65),
    "rewrite":   (0.65, 0.85),
    "skip":      (0.85, 1.01),
}

ACTION_REASONS = {
    "show":      "Content appears clean and safe to read.",
    "warn":      "Mild concerns detected. Shown with a caution label.",
    "summarize": "Moderately harmful framing detected. Showing neutral summary only.",
    "rewrite":   "Clearly toxic or biased content. Replaced with a neutral rewrite.",
    "skip":      "Severely harmful content. Hidden to protect the reader.",
}

class ActionAgent:
    name = "ActionAgent"

    def decide(
        self,
        risk_score: float,
        flags: list[str],
        user_preferences: dict = None,
    ) -> dict:
        """
        Decide action for a post based on risk score and flags.
        Returns action string and reason.
        """
        # Check user preferences first
        if user_preferences:
            # If user has marked this category as always-skip
            skip_flags = user_preferences.get("always_skip_flags", [])
            if any(f in skip_flags for f in flags):
                return {"action": "skip", "reason": "Skipped based on your preferences."}

            # If user prefers to always see rewrites
            if user_preferences.get("always_rewrite") and risk_score >= 0.2:
                return {"action": "rewrite", "reason": "Rewritten based on your preferences."}

        # Override: certain flags always trigger rewrite or skip regardless of score
        severe_flags = {"racism", "sexism", "ableism", "ragebait"}
        if any(f in severe_flags for f in flags) and risk_score >= 0.4:
            return {
                "action": "rewrite",
                "reason": f"Detected {', '.join(f for f in flags if f in severe_flags)}. Content rewritten for safe reading.",
            }

        # Default threshold-based decision
        for action, (low, high) in THRESHOLDS.items():
            if low <= risk_score < high:
                return {"action": action, "reason": ACTION_REASONS[action]}

        return {"action": "show", "reason": ACTION_REASONS["show"]}

    def decide_batch(
        self,
        items: list[dict],
        user_preferences: dict = None,
    ) -> list[dict]:
        """Decide actions for a batch of items."""
        results = []
        for item in items:
            decision = self.decide(
                risk_score=item.get("risk_score", 0.0),
                flags=item.get("flags", []),
                user_preferences=user_preferences,
            )
            results.append({**item, **decision})
            print(f"[ActionAgent] {item.get('trend_id', '?')} → {decision['action']}")
        return results