"""YOLO checkpoint loading and traffic sign detection."""

from dataclasses import dataclass
from itertools import groupby
import logging
from pathlib import Path

from PIL import Image

from app.config import EXPECTED_CLASSES, TRAFFIC_SIGN_CLASSES


logger = logging.getLogger(__name__)


class CheckpointError(RuntimeError):
    """A traffic sign checkpoint cannot be used."""


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    box: tuple[int, int, int, int]


@dataclass(frozen=True)
class DetectionGroup:
    label: str
    items: tuple[Detection, ...]


def group_detections(detections: list[Detection]) -> tuple[DetectionGroup, ...]:
    """Combine equal labels and rank groups by their strongest detection."""
    by_label = sorted(detections, key=lambda item: (item.label.casefold(), -item.confidence))
    groups = (
        DetectionGroup(label=items[0].label, items=items)
        for items in (tuple(group) for _, group in groupby(by_label, key=lambda item: item.label.casefold()))
    )
    return tuple(sorted(groups, key=lambda group: group.items[0].confidence, reverse=True))


def validate_checkpoint(path: Path) -> None:
    if not path.is_file():
        raise CheckpointError(f"Checkpoint belum tersedia: {path}")


def load_detector(path: Path):
    validate_checkpoint(path)
    try:
        from ultralytics import YOLO
        model = YOLO(str(path))
        if model.task != "detect":
            raise CheckpointError("Checkpoint harus berupa model deteksi objek.")
        if model.names != TRAFFIC_SIGN_CLASSES:
            raise CheckpointError(
                f"Checkpoint harus berisi tepat {EXPECTED_CLASSES} kelas rambu sesuai katalog aplikasi."
            )
        return model
    except CheckpointError:
        raise
    except Exception as exc:
        logger.exception("Failed to load YOLO checkpoint at %s", path)
        raise CheckpointError("Checkpoint tidak dapat dimuat.") from exc


def extract_detections(result) -> list[Detection]:
    if result.boxes is None:
        return []
    return [
        Detection(
            label=str(result.names[int(box.cls[0].item())]),
            confidence=float(box.conf[0].item()),
            box=tuple(int(value) for value in box.xyxy[0]),
        )
        for box in result.boxes
    ]


def predict(model, image: Image.Image, confidence: float) -> tuple[Image.Image, list[Detection]]:
    result = model.predict(source=image.convert("RGB"), conf=confidence, verbose=False)[0]
    return Image.fromarray(result.plot(pil=False)[..., ::-1]), extract_detections(result)
