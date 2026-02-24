def recommend_level(score: float) -> str:
    """Rule-based recommendation with project thresholds.

    - score < 40 -> Beginner
    - 40 <= score <= 70 -> Intermediate
    - score > 70 -> Advanced
    """
    try:
        s = float(score)
    except Exception:
        return 'Beginner'
    if s < 40:
        return 'Beginner'
    if 40 <= s <= 70:
        return 'Intermediate'
    return 'Advanced'
