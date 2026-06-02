from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from image_retrieval.index import ImageRetrievalIndex


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a lightweight acceptance check for the course submission.")
    parser.add_argument("--index", type=Path, default=Path("outputs/test_index"))
    parser.add_argument("--images", type=Path, default=Path("images"))
    parser.add_argument("--query", default="all_souls_000013.jpg")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    required = [
        args.index / "metadata.json",
        args.index / "vocabulary.npy",
        args.index / "idf.npy",
        args.index / "image_vectors.pkl",
        args.index / "inverted_file.pkl",
        args.index / "features.pkl",
        args.images / args.query,
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        print("ACCEPTANCE_CHECK_FAILED")
        print("Missing files:")
        for path in missing:
            print(f"- {path}")
        raise SystemExit(1)

    index = ImageRetrievalIndex.load(args.index)
    results = index.search_path(args.images / args.query, top_k=args.top_k, rerank_k=20)
    if not results:
        print("ACCEPTANCE_CHECK_FAILED")
        print("No retrieval results returned.")
        raise SystemExit(1)

    print("ACCEPTANCE_CHECK_PASSED")
    print(f"indexed_images={len(index.image_names)}")
    print(f"vocab_size={len(index.vocabulary)}")
    print(f"query={args.query}")
    for rank, result in enumerate(results, start=1):
        print(
            f"{rank}. {result.image_name} "
            f"score={result.score:.4f} bow={result.bow_score:.4f} "
            f"inliers={result.spatial_inliers} shared_words={result.shared_words}"
        )


if __name__ == "__main__":
    main()
