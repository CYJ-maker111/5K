from __future__ import annotations

import json
import pickle
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .features import FeatureExtractor, LocalFeatures

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass
class SearchResult:
    image_name: str
    score: float
    bow_score: float
    spatial_inliers: int
    shared_words: int


@dataclass
class QuantizedFeatures:
    local: LocalFeatures
    words: np.ndarray


class ImageRetrievalIndex:
    """Philbin-style instance retrieval index.

    This follows the retrieval pipeline in "Object retrieval with large
    vocabularies and fast spatial matching":

    1. extract affine/local descriptors,
    2. quantize descriptors into a large visual vocabulary,
    3. store tf-idf weighted visual-word vectors in an inverted file,
    4. rank by cosine similarity over shared visual words,
    5. spatially verify the top candidates and promote verified matches.

    The implementation uses OpenCV SIFT/ORB and flat k-means rather than the
    paper's very large approximate/hierarchical vocabulary, because this project
    must remain runnable on a normal course machine.
    """

    def __init__(
        self,
        image_names: list[str],
        idf: np.ndarray,
        image_vectors: list[dict[int, float]],
        inverted_file: dict[int, list[tuple[int, float]]],
        vocabulary: np.ndarray,
        features: dict[str, QuantizedFeatures],
        method: str,
        max_features: int,
    ) -> None:
        self.image_names = image_names
        self.idf = idf.astype(np.float32)
        self.image_vectors = image_vectors
        self.inverted_file = inverted_file
        self.vocabulary = vocabulary.astype(np.float32)
        self.features = features
        self.method = method
        self.max_features = max_features
        self.extractor = FeatureExtractor(method, max_features)
        self.local_matcher = cv2.BFMatcher(cv2.NORM_HAMMING if method == "orb" else cv2.NORM_L2)

    @classmethod
    def build(
        cls,
        image_dir: Path,
        vocab_size: int = 4096,
        method: str = "sift",
        max_features: int = 1600,
        limit: int | None = None,
        descriptor_sample: int = 240000,
        stop_word_fraction: float = 0.0,
    ) -> "ImageRetrievalIndex":
        image_paths = list_images(image_dir)
        if limit:
            image_paths = image_paths[:limit]

        extractor = FeatureExtractor(method, max_features)
        raw_features: dict[str, LocalFeatures] = {}
        descriptor_blocks: list[np.ndarray] = []
        for path in image_paths:
            item = extractor.extract(path)
            raw_features[item.image_name] = item
            if len(item.descriptors):
                descriptor_blocks.append(item.descriptors.astype(np.float32))

        if not descriptor_blocks:
            raise RuntimeError("No local descriptors were extracted from the image directory.")

        all_descriptors = np.vstack(descriptor_blocks)
        if len(all_descriptors) > descriptor_sample:
            rng = np.random.default_rng(42)
            selected = rng.choice(len(all_descriptors), descriptor_sample, replace=False)
            all_descriptors = all_descriptors[selected]

        vocab_size = min(vocab_size, len(all_descriptors))
        vocabulary = _cluster_descriptors(all_descriptors, vocab_size)

        quantized: dict[str, QuantizedFeatures] = {}
        document_frequency = np.zeros(vocab_size, dtype=np.int32)
        term_frequencies: list[dict[int, int]] = []
        for name, local in raw_features.items():
            words = quantize_descriptors(local.descriptors, vocabulary)
            quantized[name] = QuantizedFeatures(local=local, words=words)
            tf = _term_frequency(words)
            term_frequencies.append(tf)
            for word in tf:
                document_frequency[word] += 1

        idf = np.log((1 + len(image_paths)) / (1 + document_frequency)) + 1.0
        if stop_word_fraction > 0:
            stop_count = int(len(idf) * stop_word_fraction)
            if stop_count > 0:
                stop_words = np.argsort(document_frequency)[-stop_count:]
                idf[stop_words] = 0.0

        image_vectors = [_tfidf_vector(tf, idf) for tf in term_frequencies]
        inverted_file = _build_inverted_file(image_vectors)
        return cls(
            list(raw_features.keys()),
            idf,
            image_vectors,
            inverted_file,
            vocabulary,
            quantized,
            method,
            max_features,
        )

    def save(self, output_dir: Path) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        metadata = {
            "image_names": self.image_names,
            "method": self.method,
            "max_features": self.max_features,
            "vocab_size": int(len(self.vocabulary)),
            "index_type": "philbin_inverted_file_tfidf_spatial_verification",
        }
        (output_dir / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        np.save(output_dir / "idf.npy", self.idf)
        np.save(output_dir / "vocabulary.npy", self.vocabulary)
        with (output_dir / "image_vectors.pkl").open("wb") as f:
            pickle.dump(self.image_vectors, f)
        with (output_dir / "inverted_file.pkl").open("wb") as f:
            pickle.dump(self.inverted_file, f)
        with (output_dir / "features.pkl").open("wb") as f:
            pickle.dump(self.features, f)

    @classmethod
    def load(cls, index_dir: Path) -> "ImageRetrievalIndex":
        metadata = json.loads((index_dir / "metadata.json").read_text(encoding="utf-8"))
        with (index_dir / "features.pkl").open("rb") as f:
            features = pickle.load(f)
        if (index_dir / "image_vectors.pkl").exists() and (index_dir / "inverted_file.pkl").exists():
            with (index_dir / "image_vectors.pkl").open("rb") as f:
                image_vectors = pickle.load(f)
            with (index_dir / "inverted_file.pkl").open("rb") as f:
                inverted_file = pickle.load(f)
        else:
            # Backward compatibility for older dense indexes.
            dense = np.load(index_dir / "histograms.npy")
            image_vectors = [
                {int(word): float(value) for word, value in enumerate(row) if value > 0}
                for row in dense
            ]
            inverted_file = _build_inverted_file(image_vectors)
            features = {
                name: QuantizedFeatures(local=local, words=np.empty(0, dtype=np.int32))
                for name, local in features.items()
            }
        return cls(
            metadata["image_names"],
            np.load(index_dir / "idf.npy"),
            image_vectors,
            inverted_file,
            np.load(index_dir / "vocabulary.npy"),
            features,
            metadata["method"],
            int(metadata["max_features"]),
        )

    def search_path(self, query_path: Path, top_k: int = 12, rerank_k: int = 80) -> list[SearchResult]:
        query_features = self.extractor.extract(query_path)
        return self.search_features(query_features, top_k=top_k, rerank_k=rerank_k, exclude_name=query_path.name)

    def search_features(
        self,
        query_features: LocalFeatures,
        top_k: int = 12,
        rerank_k: int = 80,
        exclude_name: str | None = None,
    ) -> list[SearchResult]:
        query_words = quantize_descriptors(query_features.descriptors, self.vocabulary)
        query_vector = _tfidf_vector(_term_frequency(query_words), self.idf)
        bow_scores = self._score_with_inverted_file(query_vector)
        candidates = sorted(bow_scores.items(), key=lambda item: item[1], reverse=True)

        reranked: list[SearchResult] = []
        query_quantized = QuantizedFeatures(query_features, query_words)
        for image_id, bow_score in candidates[: max(top_k, rerank_k)]:
            name = self.image_names[image_id]
            if exclude_name and name == exclude_name:
                continue
            db_quantized = self.features[name]
            spatial = spatial_verify(query_quantized, db_quantized, self.local_matcher, self.idf)
            shared_words = len(set(query_vector).intersection(self.image_vectors[image_id]))
            # Philbin et al. promote spatially verified images ahead of the
            # unverified tf-idf ranking. The continuous score keeps ordering
            # stable inside both groups.
            final_score = (1.0 if spatial.inliers >= 8 else 0.0) + bow_score + spatial.weighted_inlier_score
            reranked.append(
                SearchResult(
                    image_name=name,
                    score=float(final_score),
                    bow_score=float(bow_score),
                    spatial_inliers=spatial.inliers,
                    shared_words=shared_words,
                )
            )

        reranked.sort(key=lambda item: (item.spatial_inliers >= 8, item.score), reverse=True)
        return reranked[:top_k]

    def _score_with_inverted_file(self, query_vector: dict[int, float]) -> dict[int, float]:
        scores: dict[int, float] = {}
        for word, query_weight in query_vector.items():
            for image_id, image_weight in self.inverted_file.get(word, []):
                scores[image_id] = scores.get(image_id, 0.0) + query_weight * image_weight
        return scores


@dataclass(frozen=True)
class SpatialVerification:
    inliers: int
    weighted_inlier_score: float


def list_images(image_dir: Path) -> list[Path]:
    return sorted(path for path in image_dir.iterdir() if path.suffix.lower() in IMAGE_EXTENSIONS)


def quantize_descriptors(descriptors: np.ndarray, vocabulary: np.ndarray) -> np.ndarray:
    if descriptors is None or len(descriptors) == 0:
        return np.empty(0, dtype=np.int32)
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    matches = matcher.match(descriptors.astype(np.float32), vocabulary)
    return np.asarray([match.trainIdx for match in matches], dtype=np.int32)


def spatial_verify(
    query: QuantizedFeatures,
    db: QuantizedFeatures,
    matcher: cv2.BFMatcher,
    idf: np.ndarray,
) -> SpatialVerification:
    if len(query.local.descriptors) < 8 or len(db.local.descriptors) < 8:
        return SpatialVerification(0, 0.0)

    knn = matcher.knnMatch(query.local.descriptors, db.local.descriptors, k=2)
    good = []
    for pair in knn:
        if len(pair) == 2 and pair[0].distance < 0.78 * pair[1].distance:
            good.append(pair[0])
    if len(good) < 8:
        return SpatialVerification(len(good), _matched_word_weight(good, query.words, db.words, idf))

    src = np.float32([query.local.keypoints[m.queryIdx] for m in good]).reshape(-1, 1, 2)
    dst = np.float32([db.local.keypoints[m.trainIdx] for m in good]).reshape(-1, 1, 2)
    _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
    if mask is None:
        return SpatialVerification(0, 0.0)
    inlier_matches = [match for match, keep in zip(good, mask.ravel()) if keep]
    return SpatialVerification(
        int(mask.ravel().sum()),
        _matched_word_weight(inlier_matches, query.words, db.words, idf),
    )


def _cluster_descriptors(descriptors: np.ndarray, vocab_size: int) -> np.ndarray:
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, 0.005)
    _, _, centers = cv2.kmeans(
        descriptors.astype(np.float32),
        vocab_size,
        None,
        criteria,
        3,
        cv2.KMEANS_PP_CENTERS,
    )
    return centers.astype(np.float32)


def _term_frequency(words: np.ndarray) -> dict[int, int]:
    tf: dict[int, int] = {}
    for word in words.tolist():
        tf[int(word)] = tf.get(int(word), 0) + 1
    return tf


def _tfidf_vector(term_frequency: dict[int, int], idf: np.ndarray) -> dict[int, float]:
    if not term_frequency:
        return {}
    total = float(sum(term_frequency.values()))
    vector = {
        word: float(np.sqrt(count / total) * idf[word])
        for word, count in term_frequency.items()
        if idf[word] > 0
    }
    norm = float(np.sqrt(sum(value * value for value in vector.values())))
    if norm == 0:
        return {}
    return {word: value / norm for word, value in vector.items()}


def _build_inverted_file(image_vectors: list[dict[int, float]]) -> dict[int, list[tuple[int, float]]]:
    inverted_file: dict[int, list[tuple[int, float]]] = {}
    for image_id, vector in enumerate(image_vectors):
        for word, weight in vector.items():
            inverted_file.setdefault(word, []).append((image_id, float(weight)))
    return inverted_file


def _matched_word_weight(matches: list[cv2.DMatch], query_words: np.ndarray, db_words: np.ndarray, idf: np.ndarray) -> float:
    score = 0.0
    seen: set[tuple[int, int]] = set()
    for match in matches:
        if match.queryIdx >= len(query_words) or match.trainIdx >= len(db_words):
            continue
        query_word = int(query_words[match.queryIdx])
        db_word = int(db_words[match.trainIdx])
        if query_word != db_word:
            continue
        key = (match.queryIdx, match.trainIdx)
        if key in seen:
            continue
        seen.add(key)
        score += float(idf[query_word])
    return score / max(float(len(matches)), 1.0) * 0.05
