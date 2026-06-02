from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from image_retrieval.evaluation import evaluate_index
from image_retrieval.index import ImageRetrievalIndex


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate retrieval quality using groundtruth.json.")
    parser.add_argument("--index", type=Path, default=Path("outputs/index"))
    parser.add_argument("--images", type=Path, default=Path("images"))
    parser.add_argument("--groundtruth", type=Path, default=Path("groundtruth.json"))
    parser.add_argument("--output", type=Path, default=Path("outputs/evaluation.csv"))
    parser.add_argument("--top-k", type=int, default=50)
    args = parser.parse_args()

    index = ImageRetrievalIndex.load(args.index)
    rows = evaluate_index(index, args.images, args.groundtruth, top_k=args.top_k)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["topic", "query_image", "average_precision", "precision_at_10", "relevant_found_at_10"])
        for row in rows:
            writer.writerow(
                [
                    row.topic,
                    row.query_image,
                    f"{row.average_precision:.4f}",
                    f"{row.precision_at_10:.4f}",
                    row.relevant_found_at_10,
                ]
            )
    mean_ap = sum(row.average_precision for row in rows) / len(rows) if rows else 0.0
    mean_p10 = sum(row.precision_at_10 for row in rows) / len(rows) if rows else 0.0
    print(f"queries: {len(rows)}")
    print(f"mAP@{args.top_k}: {mean_ap:.4f}")
    print(f"mean P@10: {mean_p10:.4f}")
    print(f"saved: {args.output}")


if __name__ == "__main__":
    main()
