from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from image_retrieval.index import ImageRetrievalIndex


def main() -> None:
    parser = argparse.ArgumentParser(description="Build OpenCV visual-word image retrieval index.")
    parser.add_argument("--images", type=Path, default=Path("images"))
    parser.add_argument("--output", type=Path, default=Path("outputs/index"))
    parser.add_argument("--vocab-size", type=int, default=4096)
    parser.add_argument("--method", choices=["orb", "sift"], default="sift")
    parser.add_argument("--max-features", type=int, default=1600)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--descriptor-sample", type=int, default=240000)
    parser.add_argument("--stop-word-fraction", type=float, default=0.0)
    args = parser.parse_args()

    index = ImageRetrievalIndex.build(
        args.images,
        vocab_size=args.vocab_size,
        method=args.method,
        max_features=args.max_features,
        limit=args.limit,
        descriptor_sample=args.descriptor_sample,
        stop_word_fraction=args.stop_word_fraction,
    )
    index.save(args.output)
    print(f"Indexed {len(index.image_names)} images")
    print(f"Vocabulary size: {len(index.vocabulary)}")
    print(f"Index type: inverted-file tf-idf with spatial verification")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
