"""Image Analyzer using PIL and OpenCV with a pluggable VisionModel interface.

This module provides:
- VisionModel abstract interface for future ML/LLM multimodal models
- SimpleCVModel: heuristic-based detector using OpenCV/Pillow
- analyze_images: convenience to analyze a list of image paths

Returns `ImageAnalysisResult` objects defined in `code/models.py`.
"""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional

import cv2
import numpy as np
from PIL import Image

from .config import IMAGE_QUALITY, IMAGE_QUALITY_FLAGS, STRATEGY_CONFIGS
from .models import ImageAnalysisResult, ImageQualityFlag


class VisionModel(ABC):
    """Interface for vision models (heuristic or learned).

    Implementations must provide `analyze` which accepts a path and returns
    an `ImageAnalysisResult`.
    """

    @abstractmethod
    def analyze(self, image_path: Path) -> ImageAnalysisResult:
        pass


class SimpleCVModel(VisionModel):
    """Simple heuristic-based computer vision analyzer.

    Uses OpenCV and Pillow to compute basic image-quality signals and to
    heuristically detect scratches, dents, cracks and broken screens.
    """

    def __init__(self, strategy: str = "default") -> None:
        config = IMAGE_QUALITY.copy()
        strategy_config = STRATEGY_CONFIGS.get(strategy, {})
        config.update(strategy_config)

        self.min_width = config.get("min_width", 200)
        self.min_height = config.get("min_height", 200)
        self.blur_threshold = config.get("blur_threshold", 100.0)
        self.lines_threshold = config.get("lines_threshold", 30)
        self.edge_proportion_threshold = config.get("edge_proportion_threshold", 0.02)

    def _load_image(self, path: Path) -> Optional[np.ndarray]:
        try:
            img = Image.open(path).convert("RGB")
            return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
        except Exception:
            return None

    def _variance_of_laplacian(self, gray: np.ndarray) -> float:
        return float(cv2.Laplacian(gray, cv2.CV_64F).var())

    def _brightness(self, gray: np.ndarray) -> float:
        return float(np.mean(gray))

    def _edge_proportion(self, gray: np.ndarray) -> float:
        edges = cv2.Canny(gray, 50, 150)
        return float(np.count_nonzero(edges)) / (gray.shape[0] * gray.shape[1])

    def _detect_lines(self, gray: np.ndarray) -> int:
        edges = cv2.Canny(gray, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, math.pi / 180, threshold=80, minLineLength=30, maxLineGap=10)
        if lines is None:
            return 0
        return len(lines)

    def _detect_circles(self, gray: np.ndarray) -> int:
        # Use HoughCircles to detect rounded dents or holes
        gray_blur = cv2.medianBlur(gray, 5)
        circles = cv2.HoughCircles(
            gray_blur,
            cv2.HOUGH_GRADIENT,
            dp=1.2,
            minDist=20,
            param1=50,
            param2=30,
            minRadius=5,
            maxRadius=200,
        )
        if circles is None:
            return 0
        return circles.shape[1]

    def analyze(self, image_path: Path) -> ImageAnalysisResult:
        img_arr = self._load_image(image_path)
        image_id = image_path.stem
        if img_arr is None:
            return ImageAnalysisResult(
                image_id=image_id,
                image_path=image_path,
                visible_object=None,
                visible_issue_type=None,
                object_part=None,
                severity=None,
                image_quality=[ImageQualityFlag.OBJECT_MISMATCH],
                confidence=0.0,
            )

        h, w = img_arr.shape[:2]
        gray = cv2.cvtColor(img_arr, cv2.COLOR_BGR2GRAY)

        findings = []

        # Image quality checks
        blur_var = self._variance_of_laplacian(gray)
        brightness = self._brightness(gray)
        edge_prop = self._edge_proportion(gray)

        quality_flags: List[ImageQualityFlag] = []
        if blur_var < self.blur_threshold:
            quality_flags.append(ImageQualityFlag.BLURRY)
        if brightness < 50:
            quality_flags.append(ImageQualityFlag.LOW_LIGHT)
        # Cropped: if many edge pixels near border
        border_margin = 10
        top = gray[0:border_margin, :]
        bottom = gray[-border_margin:, :]
        left = gray[:, 0:border_margin]
        right = gray[:, -border_margin:]
        border_edges = 0
        for region in (top, bottom, left, right):
            border_edges += int(np.count_nonzero(cv2.Canny(region, 50, 150)))
        border_ratio = border_edges / max(1, (h + w) * border_margin)
        if border_ratio > 0.02:
            quality_flags.append(ImageQualityFlag.CROPPED)

        # Heuristic detections
        lines_count = self._detect_lines(gray)
        circles_count = self._detect_circles(gray)

        visible_issue: Optional[str] = None
        severity_label: Optional[str] = None
        confidence = 0.0

        # Prefer circle-based detection for dents
        if circles_count >= 1:
            visible_issue = "dent"
            severity_label = "dent"
            confidence = min(0.95, 0.3 + min(1.0, circles_count / 5.0))
        elif lines_count >= self.lines_threshold:
            # Many lines -> crack or broken screen
            # Guess 'broken screen' for portrait-sized images; otherwise crack
            aspect_ratio = w / max(1, h)
            if 0.4 <= aspect_ratio <= 0.9:
                visible_issue = "broken screen"
                severity_label = "broken screen"
            else:
                visible_issue = "crack"
                severity_label = "crack"
            confidence = min(0.95, 0.2 + min(1.0, lines_count / 60.0))
        elif edge_prop > self.edge_proportion_threshold:
            visible_issue = "scratch"
            severity_label = "scratch"
            confidence = min(0.8, 0.2 + edge_prop * 5)
        else:
            visible_issue = None
            severity_label = None
            confidence = 0.0

        # Penalize confidence for poor image quality
        if ImageQualityFlag.BLURRY in quality_flags:
            confidence *= 0.5
        if ImageQualityFlag.LOW_LIGHT in quality_flags:
            confidence *= 0.7

        # Construct ImageAnalysisResult
        result = ImageAnalysisResult(
            image_id=image_id,
            image_path=image_path,
            visible_object=None,
            visible_issue_type=visible_issue,
            object_part=None,
            severity=severity_label,
            image_quality=quality_flags,
            confidence=round(float(confidence), 3),
        )

        return result


def analyze_images(image_paths: List[str], base_path: Optional[Path] = None, strategy: str = "default") -> List[ImageAnalysisResult]:
    """Convenience function to analyze multiple images using SimpleCVModel."""
    model = SimpleCVModel(strategy=strategy)
    results: List[ImageAnalysisResult] = []
    for p in image_paths:
        try:
            path = Path(p)
            if not path.is_absolute() and base_path is not None:
                path = base_path / path
            res = model.analyze(path)
        except Exception:
            res = ImageAnalysisResult(
                image_id=Path(p).stem,
                image_path=Path(p),
                visible_object=None,
                visible_issue_type=None,
                object_part=None,
                severity=None,
                image_quality=[ImageQualityFlag.OBJECT_MISMATCH],
                confidence=0.0,
            )
        results.append(res)
    return results
