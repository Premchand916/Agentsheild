import structlog
from typing import Optional
from agentshield.detection.injection import detector_pipeline, cosine_similarity

logger = structlog.get_logger()

async def evaluate_goal_drift(original_context: Optional[str], current_action_str: str) -> float:
    """
    Measures the semantic distance (goal drift) between the original request context
    and the proposed action arguments or context.
    Returns a drift score between 0.0 (no drift) and 1.0 (maximum drift).
    Falls back to 0.0 (no drift detected) if embeddings are unavailable.
    """
    if not original_context or not current_action_str:
        return 0.0
        
    try:
        orig_emb = await detector_pipeline.get_embedding(original_context)
        act_emb = await detector_pipeline.get_embedding(current_action_str)
        
        if orig_emb and act_emb:
            sim = cosine_similarity(orig_emb, act_emb)
            # Drift score is the inverse of cosine similarity
            drift_score = 1.0 - max(sim, 0.0)
            logger.info("Goal drift evaluated", similarity=f"{sim:.3f}", drift_score=f"{drift_score:.3f}")
            return drift_score
    except Exception as e:
        logger.warning("Goal drift evaluation encountered an error", error=str(e))
        
    return 0.0
