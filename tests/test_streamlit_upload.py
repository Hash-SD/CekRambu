"""End-to-end check for uploading one image in Streamlit."""

from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image
from streamlit.testing.v1 import AppTest

from app.config import MODEL_PATH
from app.main import format_class_names


@pytest.mark.parametrize(
    ("labels", "expected"),
    [
        ((), "Tidak ada rambu"),
        (("Dilarang Masuk",), "Dilarang Masuk"),
        (("Dilarang Masuk", "Dilarang Parkir"), "Dilarang Masuk dan Dilarang Parkir"),
        (("Dilarang Masuk", "Dilarang Parkir", "SPBU"), "Dilarang Masuk, Dilarang Parkir, dan SPBU"),
        (("A", "B", "C", "D"), "A, B, C, dan D"),
    ],
)
def test_class_name_list_uses_indonesian_conjunction(labels, expected):
    assert format_class_names(labels) == expected


@pytest.mark.skipif(not MODEL_PATH.is_file(), reason="Local YOLO checkpoint unavailable")
def test_one_uploaded_image_is_detected():
    data = BytesIO()
    Image.new("RGB", (320, 240), "white").save(data, format="PNG")
    entry = Path(__file__).resolve().parents[1] / "streamlit_app.py"

    app = AppTest.from_file(str(entry)).run(timeout=30)
    assert any("--page: #ffffff" in item.value for item in app.get("html"))
    assert app.file_uploader[0].label == "Pilih gambar rambu"
    assert not app.info
    app.file_uploader[0].upload("coba.png", data.getvalue(), "image/png").run(timeout=60)

    assert not app.exception
    assert not app.error
    assert len(app.get("image")) == 2
    assert any(item.value == "Hasil deteksi = Tidak ada rambu" for item in app.subheader)

    elements = list(app.main)
    summary_index = next(
        index for index, element in enumerate(elements)
        if type(element).__name__ == "Subheader" and "Hasil deteksi" in element.value
    )
    image_indices = [
        index for index, element in enumerate(elements)
        if type(element).__name__ == "Image"
    ]
    metadata_index = next(
        index for index, element in enumerate(elements)
        if type(element).__name__ == "Html" and "Berkas aktif:" in element.value
    )
    assert summary_index < min(image_indices)
    assert max(image_indices) < metadata_index


def test_single_detection_summary_precedes_images_and_file_metadata_follows():
    script = '''
from types import SimpleNamespace
from PIL import Image
import app.main as app
from app.config import TRAFFIC_SIGN_CLASSES
from app.detector import Detection

app.get_model = lambda *args: SimpleNamespace(names=dict(TRAFFIC_SIGN_CLASSES))
app.run_cached_inference = lambda *args: (
    Image.new("RGB", (1080, 1920), "white"),
    [Detection("Dilarang Berhenti", 0.709, (153, 296, 667, 790))],
    100,
)
app.cached_encode_png = lambda *args: b"png"
app.render_results(
    Image.new("RGB", (1080, 1920), "white"),
    0.15,
    file_name="1 (52)_jpg.rf.NK21UaWX5rmAx5RhORRe.jpg",
    file_size_bytes=123802,
)
'''
    app = AppTest.from_string(script).run(timeout=30)

    assert not app.exception
    assert [metric.value for metric in app.metric] == ["1 rambu", "70.9%", "70.9%"]
    elements = list(app.main)
    detail_index = next(
        index for index, element in enumerate(elements)
        if type(element).__name__ == "Html" and "Kotak: [153, 296, 667, 790]" in element.value
    )
    image_indices = [index for index, element in enumerate(elements) if type(element).__name__ == "Image"]
    metadata_index = next(
        index for index, element in enumerate(elements)
        if type(element).__name__ == "Html" and "Berkas aktif:" in element.value
    )
    assert detail_index < min(image_indices) < max(image_indices) < metadata_index
    assert any(
        item.value == "Hasil deteksi = Dilarang Berhenti" for item in app.subheader
    )
    assert "Dilarang Berhenti" in elements[detail_index].value
    assert "Larangan" in elements[detail_index].value
    metadata = elements[metadata_index].value
    assert "1080 × 1920 px" in metadata
    assert "120.9 KB" in metadata
    assert "Ambang: 15%" in metadata
    assert "100 ms" in metadata
    assert not app.expander


def test_three_top_groups_show_and_remaining_groups_have_toggle():
    script = '''
from types import SimpleNamespace
from PIL import Image
import app.main as app
from app.config import TRAFFIC_SIGN_CLASSES
from app.detector import Detection

app.get_model = lambda *args: SimpleNamespace(names=dict(TRAFFIC_SIGN_CLASSES))
app.run_cached_inference = lambda *args: (
    Image.new("RGB", (320, 240), "white"),
    [
        Detection("Tempat Parkir", 0.45, (1, 1, 10, 10)),
        Detection("Dilarang Masuk", 0.9, (2, 2, 20, 20)),
        Detection("Rumah Sakit", 0.7, (3, 3, 30, 30)),
        Detection("SPBU", 0.6, (4, 4, 40, 40)),
        Detection("Masjid", 0.5, (5, 5, 50, 50)),
        Detection("Tempat Parkir", 0.65, (6, 6, 60, 60)),
        Detection("Tempat Parkir", 0.55, (7, 7, 70, 70)),
    ],
    100,
)
app.cached_encode_png = lambda *args: b"png"
app.render_results(Image.new("RGB", (320, 240), "white"), 0.15)
'''
    app = AppTest.from_string(script).run(timeout=30)

    assert not app.exception
    assert app.metric[0].value == "7 rambu"
    assert any(
        item.value == (
            "Hasil deteksi = Dilarang Masuk, Rumah Sakit, Tempat Parkir, SPBU, dan Masjid"
        )
        for item in app.subheader
    )
    assert not app.expander
    detail_button = next(button for button in app.button if button.label == "Buka rincian")
    assert any("Lihat 2 jenis lainnya" in button.label for button in app.button)
    assert any("Tempat Parkir" in item.value and "3 rambu" in item.value for item in app.get("html"))
    visible_rows = [
        item.value for item in app.get("html") if 'class="det-row"' in item.value
    ]
    assert len(visible_rows) == 3
    assert all(label in row for label, row in zip(("Dilarang Masuk", "Rumah Sakit", "Tempat Parkir"), visible_rows))

    detail_button.click().run(timeout=30)
    detail_cards = [
        item.value for item in app.get("html") if 'class="det-detail-card"' in item.value
    ]
    assert len(detail_cards) == 3
    assert all(f"Rambu {index}" in card for index, card in enumerate(detail_cards, start=1))
    assert all("<strong>Tempat Parkir" not in card for card in detail_cards)

    more_button = next(button for button in app.button if "Lihat 2 jenis lainnya" in button.label)
    more_button.click().run(timeout=30)
    expanded_rows = [
        item.value for item in app.get("html") if 'class="det-row"' in item.value
    ]
    assert len(expanded_rows) == 5
    assert "SPBU" in expanded_rows[3]
    assert "Masjid" in expanded_rows[4]


def test_no_detection_heading_has_no_class_names():
    script = '''
from types import SimpleNamespace
from PIL import Image
import app.main as app
from app.config import TRAFFIC_SIGN_CLASSES

app.get_model = lambda *args: SimpleNamespace(names=dict(TRAFFIC_SIGN_CLASSES))
app.run_cached_inference = lambda *args: (
    Image.new("RGB", (2, 2), "white"), [], 10
)
app.cached_encode_png = lambda *args: b"png"
app.render_results(Image.new("RGB", (2, 2), "white"), 0.25)
'''
    app = AppTest.from_string(script).run(timeout=30)

    assert not app.exception
    assert any(item.value == "Hasil deteksi = Tidak ada rambu" for item in app.subheader)
