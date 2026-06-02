from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .index import ImageRetrievalIndex


@dataclass(frozen=True)
class QueryEvaluation:
    topic: str
    query_image: str
    average_precision: float
    precision_at_10: float
    relevant_found_at_10: int


def load_groundtruth(path: Path) -> dict[str, dict[str, list[str]]]:
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate_index(
    index: ImageRetrievalIndex,
    image_dir: Path,
    groundtruth_path: Path,
    top_k: int = 50,
) -> list[QueryEvaluation]:
    groundtruth = load_groundtruth(groundtruth_path)
    evaluations: list[QueryEvaluation] = []
    for topic, labels in groundtruth.items():
        relevant = set(labels.get("ok", [])) | set(labels.get("good", []))
        for query_name in labels.get("query", []):
            query_path = image_dir / query_name
            if not query_path.exists():
                continue
            results = index.search_path(query_path, top_k=top_k, rerank_k=max(80, top_k))
            ranked = [item.image_name for item in results]
            ap = average_precision(ranked, relevant)
            p10 = precision_at_k(ranked, relevant, 10)
            evaluations.append(
                QueryEvaluation(
                    topic=topic,
                    query_image=query_name,
                    average_precision=ap,
                    precision_at_10=p10,
                    relevant_found_at_10=sum(1 for name in ranked[:10] if name in relevant),
                )
            )
    return evaluations


def average_precision(ranked: list[str], relevant: set[str]) -> float:
    if not relevant:
        return 0.0
    hits = 0
    precision_sum = 0.0
    for rank, image_name in enumerate(ranked, start=1):
        if image_name in relevant:
            hits += 1
            precision_sum += hits / rank
    return precision_sum / min(len(relevant), len(ranked))


def precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    if k <= 0:
        return 0.0
    return sum(1 for name in ranked[:k] if name in relevant) / k

