import random
import re
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from database import get_db
from models import Dataset
from datasets.service import seed_datasets

router = APIRouter(prefix="/agent", tags=["agent"])

# ─── Schemas ────────────────────────────────────────────────
class ChatMessage(BaseModel):
    role: str   # "user" | "assistant"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessage]] = []
    user_balance: Optional[float] = 0.0

class MatchedDataset(BaseModel):
    id: int
    name: str
    category: str
    dynamic_price: float
    quality_score: float
    tags: Optional[str]
    match_score: float
    match_reason: str

class SuggestedMission(BaseModel):
    title: str
    description: str
    category: str
    reward_tokens: float
    estimated_time: str

class ChatResponse(BaseModel):
    reply: str
    matched_datasets: List[MatchedDataset]
    suggested_mission: Optional[SuggestedMission]
    intent: str       # "found" | "partial" | "none" | "greeting" | "help" | "clarify"


# ─── Stopwords & Keywords ────────────────────────────────────
STOPWORDS = {
    "le", "la", "les", "un", "une", "des", "ce", "cette", "ces", "de", "du", "en", "au", "aux", 
    "avec", "pour", "dans", "data", "donnee", "donnees", "dataset", "datasets", "besoin", 
    "cherche", "veux", "je", "l", "d", "qu", "qui", "que", "est", "sont", "pourrait", "avoir",
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "me", "my",
    "svp", "please", "recherche", "trouver", "donne"
}

# Broad category terms (Generic signal)
CATEGORY_GENERIC = {
    "images":      ["image", "photo", "picture", "visual", "vision", "img", "jpg", "png", "photograph", "cv"],
    "medical":     ["medical", "health", "hospital", "sante", "hopital", "clinical", "clinique"],
    "audio":       ["audio", "sound", "speech", "voice", "son", "parole", "voix", "recording", "enregistrement"],
    "text":        ["text", "nlp", "texte", "language", "langue", "corpus"],
    "annotations": ["annotation", "label", "tagged", "labeling"],
}

# Specific content terms (Strong signal)
CATEGORY_CONTENT = {
    "images":      ["dog", "cat", "animal", "plant", "flower", "street", "car", "vehicle", "face", "object",
                    "chien", "chat", "animal", "plante", "fleur", "rue", "voiture", "objet", "visage", "dashcam",
                    "satellite", "earth", "map", "geospatial", "fashion", "clothing", "mode", "habit", "sports", "video"],
    "medical":     ["xray", "x-ray", "chest", "lung", "disease", "radiology", "tumor", "diagnosis", "scan", "mri", "pneumonia",
                    "poumon", "maladie", "radiologie", "tumeur", "diagnostic", "pneumonie", "radio",
                    "brain", "cervaux", "heart", "coeur", "ecg", "skin", "peau", "melanoma"],
    "audio":       ["french", "english", "arabic", "phoneme", "transcription", "acoustic", "pronunciation",
                    "francais", "anglais", "arabe", "accent", "prononciation", "bird", "oiseau", "noise", "bruit"],
    "text":        ["sentiment", "review", "opinion", "translation", "multilingual", "paragraph", "article", "tweet", "comment",
                    "avis", "opinion", "traduction", "multilingue", "commentaire", "etoile", "star",
                    "finance", "stock", "bourse", "legal", "law", "loi", "avocat", "weather", "meteo", "industrial", "factory"],
    "annotations": ["bounding box", "bbox", "segment", "mask", "etiquette", "boite", "mask", "segmentation"],
}

# Mission map - restricted to image uploads for CLIP verification
DATASET_MISSION_MAP = {
    "images":      {"title": "Dataset Upload: Custom Vision", "description": "Contribute a dataset of original images for this category. Minimum 20 files.", "reward_tokens": 15.0, "estimated_time": "30 min"},
    "medical":     {"title": "Dataset Upload: Medical Visuals", "description": "Upload a batch of medical scans or X-ray imagery for healthcare datasets.", "reward_tokens": 30.0, "estimated_time": "1 hour"},
    "audio":       {"title": "Dataset Upload: Audio Context", "description": "Provide a collection of images representing specific sound environments (Dataset contribution).", "reward_tokens": 20.0, "estimated_time": "45 min"},
    "text":        {"title": "Dataset Upload: Document Text", "description": "Upload a batch of document imagery for visual text extraction datasets.", "reward_tokens": 12.0, "estimated_time": "30 min"},
    "annotations": {"title": "Dataset Upload: Labeled Objects", "description": "Contribute a set of images for future object detection annotation datasets.", "reward_tokens": 18.0, "estimated_time": "45 min"},
}

GREETING_TRIGGERS = ["hello", "hi", "hey", "bonjour", "salut", "bonsoir", "hola", "ciao", "yo"]
HELP_TRIGGERS = ["help", "aide", "comment", "how", "quoi", "what", "explain", "?"]

RESPONSES_FOUND = [
    "J'ai trouvé exactement ce qu'il vous faut ! Voici le(s) dataset(s) correspondant à votre recherche :",
    "Voici les données disponibles qui correspondent à vos critères précis :",
]
RESPONSES_PARTIAL = [
    "Je n'ai pas de dataset exact pour cette recherche spécifique, mais voici des options dans le domaine **{cat}** :",
]
RESPONSES_NONE = [
    "Aucun dataset ne correspond précisément à votre demande. Voulez-vous que je génère une **mission sur mesure** pour collecter ces données ?",
]
RESPONSES_CLARIFY = [
    "Désolé, je ne suis pas sûr de comprendre quel type de données vous recherchez. S'agit-il d'images, de fichiers audio, de texte ou de données médicales ?",
]

RESPONSES_GREETING = [
    "👋 Bienvenue sur DataChain ! Je suis votre **Agent IA**. Décrivez-moi précisément les données dont vous avez besoin.",
]

RESPONSES_HELP = [
    "Je peux vous aider à trouver des datasets ou à créer des missions. Exemples : *\"images de chats\"*, *\"parole en français\"*, *\"radio de poumons\"*.",
]


def tokenize(text: str) -> List[str]:
    # Support for l', d', j' prefixes common in French
    text = text.replace("l'", "le ").replace("d'", "de ").replace("j'", "je ")
    raw_tokens = re.findall(r'\w+', text.lower())
    tokens = []
    for t in raw_tokens:
        if t in STOPWORDS or len(t) < 2:
            continue
        # Simple stemming for French/English plurals (removes trailing 's' if word > 3 chars)
        if len(t) > 3 and t.endswith('s'):
            # Avoid stemming specific words if needed, but for dog/cat/chien/chat it works
            t = t[:-1]
        tokens.append(t)
    return tokens


def score_dataset(dataset: Dataset, tokens: List[str]) -> tuple[float, str]:
    if not tokens:
        return 0.0, ""
        
    score = 0.0
    reasons = []

    name_words = set(tokenize(dataset.name))
    tag_words  = set(tokenize(dataset.tags or ""))
    content_words = set(CATEGORY_CONTENT.get(dataset.category, []))
    generic_words = set(CATEGORY_GENERIC.get(dataset.category, []))

    has_strong_signal = False
    
    for tok in tokens:
        if tok in name_words:
            score += 0.6
            reasons.append(f"nom '{tok}'")
            has_strong_signal = True
        if tok in tag_words:
            score += 0.5
            reasons.append(f"tag '{tok}'")
            has_strong_signal = True
        if tok in content_words:
            score += 0.4
            reasons.append(f"contenu '{tok}'")
            has_strong_signal = True
        
        # Generic match (weak)
        if tok in generic_words:
            score += 0.05

    # Category name direct match
    if dataset.category in tokens:
        score += 0.3
        reasons.append(f"domaine '{dataset.category}'")

    # STRICTURE: Reset score if no strong signal and it's not a category-only query
    if not has_strong_signal and score < 0.4:
        return 0.0, ""

    reason = ", ".join(dict.fromkeys(reasons)) if reasons else ""
    return min(score, 1.0), reason


def detect_category_from_message(tokens: List[str]) -> Optional[str]:
    best_cat, best_score = None, 0
    for cat in CATEGORY_GENERIC.keys():
        current_score = 0
        gen = CATEGORY_GENERIC[cat]
        con = CATEGORY_CONTENT[cat]
        for t in tokens:
            if t in gen: current_score += 1
            if t in con: current_score += 4 # Content is much more important
        if current_score > best_score:
            best_cat, best_score = cat, current_score
    return best_cat if best_score >= 1 else None


@router.post("/chat", response_model=ChatResponse)
def chat_with_agent(payload: ChatRequest, db: Session = Depends(get_db)):
    seed_datasets(db)
    datasets = db.query(Dataset).all()

    msg_lower = payload.message.lower().strip()
    tokens = tokenize(msg_lower)

    # 1. Greeting detection
    if any(g in tokens for g in GREETING_TRIGGERS) and len(tokens) <= 3:
        return ChatResponse(
            reply=random.choice(RESPONSES_GREETING),
            matched_datasets=[], suggested_mission=None, intent="greeting"
        )

    # 2. Help detection
    if any(h in tokens for h in HELP_TRIGGERS) and len(tokens) <= 2:
        return ChatResponse(
            reply=random.choice(RESPONSES_HELP),
            matched_datasets=[], suggested_mission=None, intent="help"
        )

    # 3. Score all datasets
    scored = []
    for d in datasets:
        sc, reason = score_dataset(d, tokens)
        if sc >= 0.3: # Stricter threshold for displaying
            scored.append((sc, d, reason))

    scored.sort(key=lambda x: x[0], reverse=True)

    # Strong matches
    strong = [(sc, d, r) for sc, d, r in scored if sc >= 0.5]
    # Weak matches
    weak   = [(sc, d, r) for sc, d, r in scored if 0.3 <= sc < 0.5]

    matched_out: List[MatchedDataset] = []

    if strong:
        for sc, d, r in strong[:3]:
            matched_out.append(MatchedDataset(
                id=d.id, name=d.name, category=d.category,
                dynamic_price=d.dynamic_price, quality_score=d.quality_score,
                tags=d.tags, match_score=round(sc, 2), match_reason=r,
            ))
        return ChatResponse(
            reply=random.choice(RESPONSES_FOUND),
            matched_datasets=matched_out, suggested_mission=None, intent="found"
        )

    # If no strong match, try to identify category for mission or weak match
    cat = detect_category_from_message(tokens)
    
    if weak and cat:
        for sc, d, r in weak[:2]:
            matched_out.append(MatchedDataset(
                id=d.id, name=d.name, category=d.category,
                dynamic_price=d.dynamic_price, quality_score=d.quality_score,
                tags=d.tags, match_score=round(sc, 2), match_reason=r,
            ))
        m_data = DATASET_MISSION_MAP[cat]
        return ChatResponse(
            reply=random.choice(RESPONSES_PARTIAL).format(cat=cat),
            matched_datasets=matched_out,
            suggested_mission=SuggestedMission(category=cat, **m_data),
            intent="partial"
        )

    if cat:
        m_data = DATASET_MISSION_MAP[cat]
        return ChatResponse(
            reply=random.choice(RESPONSES_NONE),
            matched_datasets=[],
            suggested_mission=SuggestedMission(category=cat, **m_data),
            intent="none"
        )

    # If nothing found and no category identified -> Clarify
    if not tokens:
        return ChatResponse(
            reply=random.choice(RESPONSES_GREETING),
            matched_datasets=[], suggested_mission=None, intent="greeting"
        )
        
    return ChatResponse(
        reply=random.choice(RESPONSES_CLARIFY),
        matched_datasets=[], suggested_mission=None, intent="clarify"
    )
