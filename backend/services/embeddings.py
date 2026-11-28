import hashlib
import math
import re

from core.config import get_settings


class EmbeddingService:
    """Deterministic local embeddings keep Demo Mode useful and make retrieval testable."""

    @staticmethod
    def get_embedding(text: str) -> list[float]:
        dimension = get_settings().embedding_dimension
        vector = [0.0] * dimension
        tokens = re.findall(r"[a-zA-Z0-9][a-zA-Z0-9_-]{1,}", text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode()).digest()
            index = int.from_bytes(digest[:4], "big") % dimension
            sign = 1.0 if digest[4] % 2 else -1.0
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [round(value / norm, 8) for value in vector]

    @staticmethod
    def cosine_similarity(left: list[float] | None, right: list[float] | None) -> float:
        if left is None or right is None or len(left) == 0 or len(right) == 0:
            return 0.0
        return max(0.0, min(1.0, sum(a * b for a, b in zip(left, right))))
