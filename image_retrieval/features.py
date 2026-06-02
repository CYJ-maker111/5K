from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class LocalFeatures:
    image_name: str
    keypoints: np.ndarray
    descriptors: np.ndarray
    shape: tuple[int, int]


class FeatureExtractor:
    """Extract local descriptors with OpenCV.

    ORB is the default because it is fast and patent-free. If the local OpenCV
    build exposes SIFT, pass method="sift" for float descriptors.
    """

    def __init__(self, method: str = "sift", max_features: int = 1600) -> None:
        self.method = method.lower()
        self.max_features = max_features
        if self.method == "sift":
            if not hasattr(cv2, "SIFT_create"):
                raise RuntimeError("This OpenCV build does not provide SIFT.")
            self.detector = cv2.SIFT_create(nfeatures=max_features)
        elif self.method == "orb":
            self.detector = cv2.ORB_create(
                nfeatures=max_features,
                scaleFactor=1.2,
                nlevels=8,
                edgeThreshold=31,
                patchSize=31,
                fastThreshold=12,
            )
        else:
            raise ValueError(f"Unsupported feature method: {method}")

    @property
    def descriptor_dtype(self) -> str:
        return "uint8" if self.method == "orb" else "float32"

    def extract(self, image_path: Path) -> LocalFeatures:
        image = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"Cannot read image: {image_path}")
        image = _resize_for_indexing(image)
        keypoints, descriptors = self.detector.detectAndCompute(image, None)
        if descriptors is None or len(keypoints) == 0:
            descriptors = np.empty((0, 32 if self.method == "orb" else 128), dtype=self.descriptor_dtype)
            points = np.empty((0, 2), dtype=np.float32)
        else:
            points = np.asarray([kp.pt for kp in keypoints], dtype=np.float32)
            descriptors = descriptors.astype(self.descriptor_dtype, copy=False)
        return LocalFeatures(image_path.name, points, descriptors, image.shape[:2])


def _resize_for_indexing(image: np.ndarray, max_side: int = 900) -> np.ndarray:
    height, width = image.shape[:2]
    scale = max(height, width) / max_side
    if scale <= 1:
        return image
    new_size = (int(width / scale), int(height / scale))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)
