import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from personas import BOT_PERSONAS
import logger

embed_model = SentenceTransformer("all-MiniLM-L6-v2")

_index = None
_bot_ids = []
_dimension = 384


def _build_index(personas: dict):
    global _index, _bot_ids, _dimension
    _bot_ids = list(personas.keys())
    texts = [p["description"] for p in personas.values()]
    embeddings = embed_model.encode(texts, normalize_embeddings=True)
    _dimension = embeddings.shape[1]
    _index = faiss.IndexFlatIP(_dimension)
    _index.add(np.array(embeddings, dtype=np.float32))
    print(f"[router] index built with {len(_bot_ids)} personas")


def add_persona(bot_id: str, description: str, system_prompt: str, name: str = ""):
    BOT_PERSONAS[bot_id] = {
        "id": bot_id,
        "name": name or bot_id,
        "description": description,
        "system_prompt": system_prompt,
    }
    _build_index(BOT_PERSONAS)
    print(f"[router] new persona added: {bot_id}")


def route_post_to_bots(post_content: str, threshold: float = None):
    from config import SIMILARITY_THRESHOLD
    if threshold is None:
        threshold = SIMILARITY_THRESHOLD

    if _index is None:
        _build_index(BOT_PERSONAS)

    post_vec = embed_model.encode([post_content], normalize_embeddings=True)
    scores, indices = _index.search(np.array(post_vec, dtype=np.float32), len(_bot_ids))

    matched = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue
        bot_id = _bot_ids[idx]
        if score >= threshold:
            matched.append({
                "bot_id": bot_id,
                "name": BOT_PERSONAS[bot_id]["name"],
                "score": round(float(score), 4),
            })

    matched.sort(key=lambda x: x["score"], reverse=True)

    logger.log_event("routing", {
        "post": post_content,
        "threshold": threshold,
        "matched_bots": matched,
    })

    return matched


_build_index(BOT_PERSONAS)
