from types import SimpleNamespace
import sys
from io import BytesIO

import pytest
from PIL import Image

from app.detector import CheckpointError, Detection, extract_detections, group_detections, load_detector, predict, validate_checkpoint
from app.image_input import decode_image_bytes, get_image_digest, read_image
from app.config import (
    APP_TITLE,
    EXPECTED_CLASSES,
    MODEL_DISPLAY_NAME,
    MODEL_PATH,
    STITCH_DESIGN_SYSTEM,
    TRAFFIC_SIGN_CATALOG,
    TRAFFIC_SIGN_CLASSES,
    classify_sign_category,
)


def test_application_uses_new_name_and_requested_model_path():
    assert APP_TITLE == "Rambu Nusantara"
    assert MODEL_DISPLAY_NAME == "Deteksi Gambar"
    assert str(MODEL_PATH) == "yolov8n.pt"


def test_thirty_traffic_sign_classes_are_complete_and_ordered():
    assert EXPECTED_CLASSES == 30
    assert len(TRAFFIC_SIGN_CLASSES) == 30
    assert list(TRAFFIC_SIGN_CLASSES.keys()) == list(range(30))
    assert TRAFFIC_SIGN_CLASSES[0] == "Balai Pertolongan Pertama"
    assert TRAFFIC_SIGN_CLASSES[13] == "Larangan Kecepatan > 30km/jam"
    assert TRAFFIC_SIGN_CLASSES[15] == "Larangan Kendaraan MST > 10 Ton"
    assert TRAFFIC_SIGN_CLASSES[29] == "Tempat Parkir"
    assert len(TRAFFIC_SIGN_CATALOG) == 30
    assert classify_sign_category("Dilarang Parkir") == "Larangan"
    assert classify_sign_category("Perintah Lajur Kiri") == "Perintah"
    assert classify_sign_category("Hati-Hati") == "Peringatan"
    assert classify_sign_category("Tempat Parkir") == "Petunjuk"


def test_missing_checkpoint_is_rejected(tmp_path):
    with pytest.raises(CheckpointError, match="Checkpoint"):
        validate_checkpoint(tmp_path / "best.pt")


def test_base_checkpoint_is_accepted(tmp_path):
    checkpoint = tmp_path / "best.pt"
    checkpoint.write_bytes(b"model")
    validate_checkpoint(checkpoint)


def test_extract_detections_from_yolo_result():
    class Scalar:
        def __init__(self, value):
            self.value = value

        def item(self):
            return self.value

    box = SimpleNamespace(cls=[Scalar(2)], conf=[Scalar(0.91)], xyxy=[[10, 20, 40, 60]])
    result = SimpleNamespace(boxes=[box], names={2: "Batas Kecepatan"})
    detections = extract_detections(result)
    assert len(detections) == 1
    assert detections[0].label == "Batas Kecepatan"
    assert detections[0].confidence == pytest.approx(0.91)
    assert detections[0].box == (10, 20, 40, 60)


def test_extract_detections_handles_empty_result():
    assert extract_detections(SimpleNamespace(boxes=None, names={})) == []


def test_group_detections_combines_labels_and_ranks_by_peak_confidence():
    detections = [
        Detection("car", 0.45, (1, 1, 10, 10)),
        Detection("bus", 0.7, (2, 2, 20, 20)),
        Detection("Car", 0.9, (3, 3, 30, 30)),
        Detection("car", 0.6, (4, 4, 40, 40)),
    ]
    groups = group_detections(detections)
    assert [group.label for group in groups] == ["Car", "bus"]
    assert [item.confidence for item in groups[0].items] == [0.9, 0.6, 0.45]
    assert len(groups[0].items) == 3


def test_load_detector_accepts_thirty_class_detection_model(tmp_path, monkeypatch):
    checkpoint = tmp_path / "best.pt"
    checkpoint.write_bytes(b"model")
    model = SimpleNamespace(task="detect", names=dict(TRAFFIC_SIGN_CLASSES))
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=lambda path: model))
    assert load_detector(checkpoint) is model


def test_load_detector_rejects_checkpoint_with_other_class_count(tmp_path, monkeypatch):
    checkpoint = tmp_path / "yolov8n.pt"
    checkpoint.write_bytes(b"model")
    model = SimpleNamespace(task="detect", names={i: str(i) for i in range(80)})
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=lambda path: model))
    with pytest.raises(CheckpointError, match="30 kelas rambu"):
        load_detector(checkpoint)


def test_load_detector_rejects_mismatched_thirty_class_catalog(tmp_path, monkeypatch):
    checkpoint = tmp_path / "yolov8n.pt"
    checkpoint.write_bytes(b"model")
    names = dict(TRAFFIC_SIGN_CLASSES)
    names[0] = "kelas lain"
    model = SimpleNamespace(task="detect", names=names)
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=lambda path: model))
    with pytest.raises(CheckpointError, match="30 kelas rambu"):
        load_detector(checkpoint)


def test_load_detector_rejects_other_model_task(tmp_path, monkeypatch):
    checkpoint = tmp_path / "best.pt"
    checkpoint.write_bytes(b"model")
    model = SimpleNamespace(task="classify", names={i: str(i) for i in range(30)})
    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=lambda path: model))
    with pytest.raises(CheckpointError, match="deteksi objek"):
        load_detector(checkpoint)


def test_load_detector_logs_underlying_failure(tmp_path, monkeypatch, caplog):
    checkpoint = tmp_path / "yolov8n.pt"
    checkpoint.write_bytes(b"model")

    def fail_to_load(_path):
        raise RuntimeError("missing native library")

    monkeypatch.setitem(sys.modules, "ultralytics", SimpleNamespace(YOLO=fail_to_load))

    with pytest.raises(CheckpointError, match="Checkpoint tidak dapat dimuat"):
        load_detector(checkpoint)

    assert "missing native library" in caplog.text
    assert any(record.exc_info for record in caplog.records)


def test_predict_returns_annotated_image_and_no_detections(monkeypatch):
    image = Image.new("RGB", (2, 2), "red")
    class ImageArray:
        def __getitem__(self, key):
            return self

    monkeypatch.setattr(Image, "fromarray", lambda array: image)
    result = SimpleNamespace(
        boxes=None,
        names={},
        plot=lambda pil: ImageArray(),
    )
    model = SimpleNamespace(predict=lambda **kwargs: [result])
    annotated, detections = predict(model, image, 0.25)
    assert annotated.size == (2, 2)
    assert detections == []


def test_read_image_accepts_png():
    data = BytesIO()
    Image.new("RGB", (2, 2), "red").save(data, format="PNG")
    assert read_image(SimpleNamespace(getvalue=data.getvalue)).size == (2, 2)


def test_read_image_rejects_other_format():
    data = BytesIO()
    Image.new("RGB", (2, 2), "red").save(data, format="GIF")
    with pytest.raises(ValueError, match="JPG atau PNG"):
        read_image(SimpleNamespace(getvalue=data.getvalue))


def test_read_image_rejects_oversized_file():
    with pytest.raises(ValueError, match="5 MB"):
        read_image(SimpleNamespace(getvalue=lambda: b"x" * (5 * 1024 * 1024 + 1)))


def test_decode_image_bytes_and_digest_are_deterministic():
    data = BytesIO()
    Image.new("RGB", (16, 12), "blue").save(data, format="PNG")
    raw = data.getvalue()
    img = decode_image_bytes(raw)
    assert img.size == (16, 12)
    assert get_image_digest(raw) == get_image_digest(raw)
    assert len(get_image_digest(raw)) == 64


def test_stitch_design_system_tokens_are_configured():
    theme = STITCH_DESIGN_SYSTEM["theme"]
    assert theme["colorMode"] == "LIGHT"
    assert theme["colorVariant"] == "TONAL_SPOT"
    assert theme["headlineFont"] == "PLUS_JAKARTA_SANS"
    assert theme["bodyFont"] == "INTER"
    assert theme["labelFont"] == "JETBRAINS_MONO"
    assert theme["roundness"] == "ROUND_TWELVE"
