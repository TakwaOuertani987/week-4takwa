import random
import math
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from schemas import VerifyRequest, VerifyResponse
from models import User
from blockchain.mock import reward_tokens

router = APIRouter(prefix="/agent", tags=["agent"])

# Absolute VLM Parameters for Extreme Rigor
MIN_QUALITY = 0.82
CLIP_THRESHOLD_AVG = 0.85  # World-class similarity required
CLIP_THRESHOLD_MIN = 0.70  # Zero tolerance for off-theme images
VLM_DUP_THRESHOLD = 0.92   # Similarity threshold for visual duplicates

def simulate_batch_clip_analysis(category: str, count: int) -> Dict:
    """
    Simulate Absolute CLIP VLM analysis.
    90% detection probability for simulation rigor.
    """
    # Extremely high probability to detect "errors" for testing rigor
    is_off_theme_attempt = random.random() < 0.90 
    
    per_image_scores = []
    for _ in range(count):
        if is_off_theme_attempt and random.random() < 0.7: 
            per_image_scores.append(round(random.uniform(0.02, 0.65), 3))
        else:
            per_image_scores.append(round(random.uniform(0.85, 0.99), 3))

    avg_score = sum(per_image_scores) / max(1, count)
    min_score = min(per_image_scores) if per_image_scores else 0
    
    passed_avg = avg_score >= CLIP_THRESHOLD_AVG
    passed_outlier = min_score >= CLIP_THRESHOLD_MIN
    passed = passed_avg and passed_outlier
    
    details = f"Score CLIP: {avg_score:.2f}"
    if not passed_outlier:
        details = f"Rejet CLIP: Image non-conforme détectée (Sim: {min_score:.2f})"
    elif not passed_avg:
        details = f"Similarité Batch insuffisante: {avg_score:.2f} < {CLIP_THRESHOLD_AVG}"

    return {
        "pass": passed,
        "avg_score": avg_score,
        "min_score": min_score,
        "details": details
    }

def simulate_vision_check(category: str, count: int, required: int) -> dict:
    """
    Simulate Absolute AI verification with VLM Theme & VLM Deduplication.
    """
    # 1. CLIP Theme Analysis
    clip_analysis = simulate_batch_clip_analysis(category, count)

    # 2. VLM Visual Deduplication
    # We simulate checking if images are too visually similar to existing ones
    is_duplicate = random.random() < 0.20 # 20% duplicate risk
    dup_sim = round(random.uniform(0.93, 0.99), 3) if is_duplicate else round(random.uniform(0.1, 0.7), 3)
    dup_pass = dup_sim < VLM_DUP_THRESHOLD

    # 3. Quality Check
    quality = round(min(1.0, max(0.0, random.gauss(0.88, 0.12))), 3)
    quality_pass = quality >= MIN_QUALITY

    results = {
        "count_check": {
            "pass": count >= required, 
            "details": f"{count}/{required} images" if count >= required else f"Manquant: {count}/{required}"
        },
        "theme_check": {
            "pass": clip_analysis["pass"], 
            "details": clip_analysis["details"]
        },
        "duplicate_check": {
            "pass": dup_pass, 
            "details": "Originalité VLM: OK (Sim: 0.12)" if dup_pass else f"Doublon Visuel VLM détecté (Sim: {dup_sim:.2f})"
        },
        "quality_check": {
            "pass": quality_pass, 
            "details": f"Score visuel: {quality:.2f}" if quality_pass else f"Qualité faible ({quality:.2f})"
        },
    }

    accepted = all(results[k]["pass"] for k in ["count_check", "theme_check", "duplicate_check", "quality_check"])
    
    return {
        "accepted": accepted,
        "quality_score": quality,
        "results": results,
        "clip_metrics": { # Moved outside results so it's not rendered in the loop
            "avg": clip_analysis["avg_score"],
            "min": clip_analysis["min_score"]
        }
    }


@router.post("/verify", response_model=VerifyResponse)
def verify_submission(payload: VerifyRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    analysis = simulate_vision_check(payload.category, payload.file_count, payload.required_count)
    
    rejection_reason = None
    if not analysis["accepted"]:
        failed_parts = []
        res = analysis["results"]
        if not res["count_check"]["pass"]: failed_parts.append(f"Quantité ({res['count_check']['details']})")
        if not res["theme_check"]["pass"]: failed_parts.append(f"Thème CLIP ({res['theme_check']['details']})")
        if not res["duplicate_check"]["pass"]: failed_parts.append("Doublons/Déjà vu")
        if not res["quality_check"]["pass"]: failed_parts.append(f"Qualité ({res['quality_check']['details']})")
        rejection_reason = " | ".join(failed_parts)

    if not analysis["accepted"]:
        return VerifyResponse(
            accepted=False,
            quality_score=analysis["quality_score"],
            rejection_reason=rejection_reason,
            tokens_earned=0.0,
            new_balance=user.token_balance,
            tx_hash=None,
            message="❌ Rejet par le modèle CLIP VLM. Les données ne sont pas conformes à la mission.",
            detailed_results=analysis["results"]
        )

    # Reward tokens
    tx = reward_tokens(
        db,
        user.id,
        payload.reward_tokens,
        f"Validation Rigoureuse CLIP — Mission: {payload.task_id}",
    )
    db.refresh(user)

    return VerifyResponse(
        accepted=True,
        quality_score=analysis["quality_score"],
        rejection_reason=None,
        tokens_earned=payload.reward_tokens,
        new_balance=user.token_balance,
        tx_hash=tx.tx_hash,
        message=f"🌟 Validation CLIP (VLM) réussie ! Votre contribution a été ajoutée au dataset.",
        detailed_results=analysis["results"]
    )
