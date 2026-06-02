class RiskService:
    """Maps a continuous probability/severity into discrete risk bands.

    Bands intentionally favour over-reporting in the high range — operators
    pulling up the 'extreme' shortlist on a transportation-ops dashboard
    would rather review a false-alarm cell than miss an emerging cluster.
    """

    @staticmethod
    def band(score: float) -> str:
        if score >= 0.80:
            return "extreme"
        if score >= 0.60:
            return "high"
        if score >= 0.35:
            return "med"
        return "low"

    @staticmethod
    def severity_to_score(severity: int) -> float:
        # Linearly normalize the 4-class severity to [0.25, 1.0].
        return max(0.0, min(1.0, severity / 4.0))

    @staticmethod
    def fuse(model_proba: float, severity_norm: float, weather_penalty: float = 0.0) -> float:
        # Convex combination of model output + severity prior + weather penalty.
        score = 0.65 * model_proba + 0.25 * severity_norm + 0.10 * weather_penalty
        return max(0.0, min(1.0, score))
