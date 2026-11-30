"""Traffic sign application settings, Stitch design tokens, and 30-class Indonesian traffic sign catalog."""

from dataclasses import dataclass
from pathlib import Path

APP_TITLE = "Rambu Nusantara"
MODEL_DISPLAY_NAME = "Deteksi Gambar"
APP_VERSION = "1.0.0"
EXPECTED_CLASSES = 30
MODEL_PATH = Path("yolov8n.pt")
MAX_UPLOAD_BYTES = 5 * 1024 * 1024

STITCH_DESIGN_SYSTEM = {
    "displayName": "Rambu Nusantara · Nusantara Traffic Telemetry",
    "theme": {
        "colorMode": "LIGHT",
        "colorVariant": "TONAL_SPOT",
        "customColor": "#1D4ED8",
        "overrideNeutralColor": "#F8FAFC",
        "overridePrimaryColor": "#1D4ED8",
        "overrideSecondaryColor": "#047857",
        "overrideTertiaryColor": "#DC2626",
        "headlineFont": "PLUS_JAKARTA_SANS",
        "bodyFont": "INTER",
        "labelFont": "JETBRAINS_MONO",
        "roundness": "ROUND_TWELVE",
    },
}

TRAFFIC_SIGN_CLASSES: dict[int, str] = {
    0: "Balai Pertolongan Pertama",
    1: "Banyak Anak-Anak",
    2: "Dilarang Belok Kanan",
    3: "Dilarang Berhenti",
    4: "Dilarang Berjalan Terus",
    5: "Dilarang Masuk",
    6: "Dilarang Mendahului",
    7: "Dilarang Parkir",
    8: "Dilarang Putar Balik",
    9: "Gereja",
    10: "Hati-Hati",
    11: "Jalur Penyebrangan",
    12: "Lampu Lalu Lintas",
    13: "Larangan Kecepatan > 30km/jam",
    14: "Larangan Kecepatan > 40km/jam",
    15: "Larangan Kendaraan MST > 10 Ton",
    16: "Masjid",
    17: "Pemberhentian Bus",
    18: "Perintah Ikuti Bundaran",
    19: "Perintah Jalur Sepeda",
    20: "Perintah Lajur Kiri",
    21: "Perintah Pilih Satu Jalur",
    22: "Persimpangan 3 Prioritas",
    23: "Persimpangan 3 Sisi Kanan Prioritas",
    24: "Persimpangan 3 Sisi Kiri Prioritas",
    25: "Persimpangan Empat",
    26: "Putar Balik",
    27: "Rumah Sakit",
    28: "SPBU",
    29: "Tempat Parkir",
}


@dataclass(frozen=True)
class SignClassInfo:
    id: int
    name: str
    category: str


def classify_sign_category(name: str) -> str:
    """Categorize an Indonesian traffic sign name into its functional group."""
    if name.startswith(("Dilarang", "Larangan")):
        return "Larangan"
    if name.startswith("Perintah"):
        return "Perintah"
    if name.startswith("Persimpangan") or name in {
        "Banyak Anak-Anak",
        "Hati-Hati",
        "Lampu Lalu Lintas",
    }:
        return "Peringatan"
    return "Petunjuk"


TRAFFIC_SIGN_CATALOG: tuple[SignClassInfo, ...] = tuple(
    SignClassInfo(
        id=class_id,
        name=class_name,
        category=classify_sign_category(class_name),
    )
    for class_id, class_name in TRAFFIC_SIGN_CLASSES.items()
)
