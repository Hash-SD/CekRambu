"""Streamlit interface for Indonesian traffic sign detection with Apple-inspired minimalist design."""

from io import BytesIO
from pathlib import Path
from html import escape
from textwrap import dedent
from time import perf_counter

import streamlit as st

from app.config import (
    APP_TITLE,
    APP_VERSION,
    EXPECTED_CLASSES,
    MAX_UPLOAD_BYTES,
    MODEL_DISPLAY_NAME,
    MODEL_PATH,
    TRAFFIC_SIGN_CATALOG,
    TRAFFIC_SIGN_CLASSES,
    classify_sign_category,
)
from app.detector import CheckpointError, Detection, DetectionGroup, group_detections, load_detector, predict
from app.image_input import decode_image_bytes, get_image_digest, read_image


def configure_page() -> None:
    """Configure Streamlit page metadata safely across reruns."""
    try:
        st.set_page_config(
            page_title=f"{APP_TITLE} · {MODEL_DISPLAY_NAME}",
            page_icon="🚦",
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except Exception:
        pass


configure_page()

CATEGORY_BADGE_CLASS = {
    "Larangan": "badge-larangan",
    "Perintah": "badge-perintah",
    "Peringatan": "badge-peringatan",
    "Petunjuk": "badge-petunjuk",
}


def _render_html(markup: str) -> None:
    """Render HTML cleanly without CommonMark indented-code-block interference."""
    st.html(dedent(markup).strip())


def inject_custom_css() -> None:
    """Apply the application stylesheet."""
    stylesheet = Path(__file__).with_name("styles.css").read_text(encoding="utf-8")
    st.html(f"<style>{stylesheet}</style>")


@st.cache_resource(show_spinner=False)
def get_model(path, modified_ns):
    """Cache the loaded YOLO detector across sessions until the checkpoint file changes."""
    return load_detector(path)


@st.cache_data(max_entries=32, ttl=1800, show_spinner=False)
def cached_decode_image(raw_bytes: bytes):
    """Cache image validation, EXIF normalization, and RGB decoding by raw file bytes."""
    return decode_image_bytes(raw_bytes)


@st.cache_data(max_entries=32, ttl=1800, show_spinner=False)
def cached_encode_png(image_digest: str, confidence: float, _annotated_image) -> bytes:
    """Cache PNG export bytes for instant downloading of annotated detection outputs."""
    buffer = BytesIO()
    _annotated_image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


@st.cache_data(max_entries=32, ttl=1800, show_spinner=False)
def run_cached_inference(
    _model,
    _image,
    image_digest: str,
    confidence: float,
    modified_ns: int,
) -> tuple[object, list[Detection], float]:
    """Cache YOLO inference output keyed by image SHA-256 digest, confidence, and model timestamp."""
    start = perf_counter()
    annotated, detections = predict(_model, _image, round(confidence, 2))
    elapsed_ms = (perf_counter() - start) * 1000.0
    return annotated, detections, elapsed_ms


@st.cache_data(show_spinner=False)
def build_sidebar_class_list_html(query: str) -> tuple[int, str]:
    """Cache the compact HTML list of the 30 traffic sign classes for the sidebar."""
    q = query.strip().lower()
    filtered = [
        item
        for item in TRAFFIC_SIGN_CATALOG
        if not q or q in item.name.lower() or q == str(item.id)
    ]
    if not filtered:
        return 0, ""

    rows = []
    for item in filtered:
        badge_cls = CATEGORY_BADGE_CLASS.get(item.category, "badge-petunjuk")
        rows.append(
            f'<div class="sb-class-item">'
            f'<span class="sb-class-name"><span class="sb-class-id">{item.id}:</span>{item.name}</span>'
            f'<span class="sign-badge {badge_cls}">{item.category}</span>'
            f"</div>"
        )
    return len(filtered), f'<div class="sb-class-scroll">{"".join(rows)}</div>'


def get_checkpoint_state() -> tuple[object | None, bool, str | None, int]:
    """Load cached model and report whether it matches the 30-class target."""
    modified_ns = MODEL_PATH.stat().st_mtime_ns if MODEL_PATH.is_file() else 0
    try:
        model = get_model(MODEL_PATH, modified_ns)
        is_trained = len(model.names) == EXPECTED_CLASSES
        return model, is_trained, None, modified_ns
    except CheckpointError as exc:
        return None, False, str(exc), modified_ns


def render_sidebar() -> float:
    with st.sidebar:
        _render_html(
            f"""
            <div class="sidebar-brand">
              <div class="sidebar-logo-mark" aria-hidden="true">🚦</div>
              <div class="sidebar-title-main">{APP_TITLE}</div>
              <div class="sidebar-subtitle">
                <span>{MODEL_DISPLAY_NAME}</span>
                <span class="sidebar-version">· v{APP_VERSION}</span>
              </div>
            </div>
            """
        )
        st.divider()

        st.markdown("##### Pengaturan Deteksi")
        confidence = st.slider(
            "Threshold",
            min_value=0.10,
            max_value=0.90,
            value=0.25,
            step=0.05,
            help="Batas minimum tingkat keyakinan (confidence) untuk menampilkan kotak deteksi.",
        )

        st.divider()
        st.markdown("##### Ringkasan Model")
        _render_html(
            f"""
            <div class="sb-spec-list">
              <div class="sb-spec-row">
                <div class="sb-spec-label">Cakupan Kelas</div>
                <div class="sb-spec-value">Total kelas: {EXPECTED_CLASSES}</div>
                <div class="sb-spec-desc">ID 0 (Balai Pertolongan Pertama) s.d. ID 29 (Tempat Parkir).</div>
              </div>
              <div class="sb-spec-row">
                <div class="sb-spec-label">Mesin Inferensi</div>
                <div class="sb-spec-value">{MODEL_DISPLAY_NAME}</div>
                <div class="sb-spec-desc">YOLOv8 Nano (yolov8n.pt) dengan caching di memori.</div>
              </div>
              <div class="sb-spec-row">
                <div class="sb-spec-label">Standar Evaluasi</div>
                <div class="sb-spec-value">mAP50 &amp; mAP50–95</div>
                <div class="sb-spec-desc">Diukur bersama precision dan recall pada data uji.</div>
              </div>
            </div>
            """
        )

        with st.expander(f"Daftar {EXPECTED_CLASSES} Kelas Rambu", expanded=False):
            query = st.text_input(
                "Cari rambu",
                placeholder="Cari nama atau ID (0–29)...",
                label_visibility="collapsed",
            )
            count, list_html = build_sidebar_class_list_html(query)
            if count == 0:
                st.caption("Tidak ada kelas rambu yang cocok.")
            else:
                st.caption(f"Total kelas: {EXPECTED_CLASSES} · Menampilkan {count} kelas:")
                _render_html(list_html)

        if st.button("Bersihkan Cache Inferensi", icon=":material/delete_sweep:", width="stretch"):
            st.cache_data.clear()
            st.toast("Cache gambar dan inferensi telah dibersihkan.")

        return confidence


def render_overview() -> None:
    _render_html(
        f"""
        <header class="page-header">
          <div class="page-header-main">
            <h1>Kenali rambu, temukan lokasinya</h1>
            <p>Unggah gambar atau ambil foto langsung untuk mendeteksi objek dan koordinat kotaknya dengan model <strong>{MODEL_DISPLAY_NAME}</strong>.</p>
          </div>
          <div class="page-header-badge">
            <span class="status-dot" aria-hidden="true"></span>
            <span>{MODEL_DISPLAY_NAME} · YOLOv8 Nano</span>
          </div>
        </header>
        """
    )


def _lookup_class_id(label: str) -> int | None:
    for cid, cname in TRAFFIC_SIGN_CLASSES.items():
        if cname.lower() == label.lower():
            return cid
    if label.isdigit() and int(label) in TRAFFIC_SIGN_CLASSES:
        return int(label)
    return None


def _read_uploaded_with_cache(uploaded_file) -> tuple[object, str, str, int]:
    """Read and cache uploaded image along with its digest, filename, and size in bytes."""
    if hasattr(uploaded_file, "getvalue"):
        raw_bytes = uploaded_file.getvalue()
        if isinstance(raw_bytes, (bytes, bytearray)):
            raw_bytes = bytes(raw_bytes)
            image = cached_decode_image(raw_bytes)
            digest = get_image_digest(raw_bytes)
            filename = getattr(uploaded_file, "name", "unggahan.png")
            return image, digest, filename, len(raw_bytes)
    image = read_image(uploaded_file)
    return image, "in-memory", getattr(uploaded_file, "name", "gambar.png"), 0


def _toggle_state(state_key: str) -> None:
    st.session_state[state_key] = not st.session_state.get(state_key, False)


def render_detection_group(
    group: DetectionGroup,
    object_name: str,
    image_digest: str,
    group_index: int,
    is_last: bool = False,
) -> None:
    """Show one row per label; reveal individual boxes only for duplicates."""
    matched_id = _lookup_class_id(group.label)
    display_label = TRAFFIC_SIGN_CLASSES[matched_id] if matched_id is not None else group.label
    id_prefix = f"Kelas {matched_id} · " if matched_id is not None else ""
    category_badge = ""
    if object_name == "rambu" and matched_id is not None:
        category = classify_sign_category(display_label)
        badge_cls = CATEGORY_BADGE_CLASS.get(category, "badge-petunjuk")
        category_badge = f'<span class="sign-badge {badge_cls}">{category}</span>'
    top = group.items[0]
    count = len(group.items)
    box_html = f'<span class="det-coords">Kotak: {list(top.box)}</span>' if count == 1 else ""
    confidence_label = "Keyakinan" if count == 1 else "Keyakinan tertinggi"
    pct = max(1, min(100, int(round(top.confidence * 100))))
    state_key = f"details_{image_digest}_{group.label.casefold()}"
    show_details = count > 1 and st.session_state.get(state_key, False)
    wrap_cls = "det-row-wrap is-last" if is_last and not show_details else "det-row-wrap"

    row_html = f"""
        <div class="{wrap_cls}">
          <div class="det-row">
            <div class="det-row-head">
              <div class="det-title">
                <span>{escape(id_prefix + display_label)}</span>
                {category_badge}
              </div>
              <strong class="det-count">{count} {object_name}</strong>
            </div>
            <div class="det-meta"><span>{confidence_label}: <strong>{top.confidence:.1%}</strong></span>{box_html}</div>
            <div class="conf-track"><div class="conf-fill" style="width: {pct}%;"></div></div>
          </div>
        </div>
        """
    if count > 1:
        row_col, toggle_col = st.columns([16, 1], vertical_alignment="center")
        with row_col:
            _render_html(row_html)
        with toggle_col:
            st.button(
                "Tutup rincian" if show_details else "Buka rincian",
                icon=(
                    ":material/keyboard_arrow_up:"
                    if show_details else ":material/keyboard_arrow_down:"
                ),
                key=f"detail_toggle_{image_digest}_{group_index}",
                help=f"{'Tutup' if show_details else 'Buka'} detail {display_label}",
                type="tertiary",
                on_click=_toggle_state,
                args=(state_key,),
            )
        if show_details:
            for index, item in enumerate(group.items, start=1):
                _render_html(
                    f'<div class="det-detail-card"><strong>{object_name.title()} {index}</strong> · '
                    f'Keyakinan: {item.confidence:.1%} · <span class="det-coords">Kotak: {list(item.box)}</span></div>'
                )
    else:
        _render_html(row_html)


def render_results(
    image,
    confidence: float,
    image_digest: str = "direct",
    file_name: str = "gambar.png",
    file_size_bytes: int = 0,
) -> None:
    try:
        modified_ns = MODEL_PATH.stat().st_mtime_ns if MODEL_PATH.is_file() else 0
        model = get_model(MODEL_PATH, modified_ns)
        with st.spinner("Memproses deteksi rambu..."):
            annotated, detections, elapsed_ms = run_cached_inference(
                model,
                image,
                image_digest,
                confidence,
                modified_ns,
            )
    except CheckpointError as exc:
        st.error(str(exc))
        return
    except Exception:
        st.error("Analisis gambar gagal. Periksa checkpoint dan coba gambar lain.")
        return

    is_trained = len(model.names) == EXPECTED_CLASSES
    object_name = "rambu" if is_trained else "objek"
    width, height = image.size
    size_kb = f"{file_size_bytes / 1024:.1f} KB" if file_size_bytes > 0 else "Tervalidasi"

    header_col, dl_col = st.columns([3, 1], vertical_alignment="center")
    with header_col:
        st.subheader(f"Hasil deteksi · {len(detections)} {object_name}")
    with dl_col:
        try:
            png_bytes = cached_encode_png(image_digest, round(confidence, 2), annotated)
            st.download_button(
                label="Unduh Hasil PNG",
                icon=":material/download:",
                data=png_bytes,
                file_name=f"deteksi_{file_name.rsplit('.', 1)[0]}.png",
                mime="image/png",
                width="content",
            )
        except Exception:
            pass

    if detections:
        peak_conf = max(item.confidence for item in detections)
        avg_conf = sum(item.confidence for item in detections) / len(detections)
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Terdeteksi", f"{len(detections)} {object_name}")
        m2.metric("Keyakinan Tertinggi", f"{peak_conf:.1%}")
        m3.metric("Rata-rata Keyakinan", f"{avg_conf:.1%}")

        groups = group_detections(detections)
        with st.container(border=True):
            remaining = groups[3:]
            top_groups = groups[:3]
            state_key = f"show_other_detections_{image_digest}"
            show_more = bool(remaining) and st.session_state.get(state_key, False)
            visible_count = len(top_groups) + (len(remaining) if show_more else 0)

            for index, group in enumerate(top_groups):
                render_detection_group(
                    group,
                    object_name,
                    image_digest,
                    index,
                    is_last=(index == visible_count - 1 and not remaining),
                )

            if remaining:
                label = (
                    "Sembunyikan jenis lainnya"
                    if show_more else f"Lihat {len(remaining)} jenis lainnya"
                )
                if show_more:
                    for offset, group in enumerate(remaining):
                        idx = 3 + offset
                        render_detection_group(
                            group,
                            object_name,
                            image_digest,
                            idx,
                            is_last=(idx == len(groups) - 1),
                        )
                st.button(
                    label,
                    icon=":material/expand_less:" if show_more else ":material/expand_more:",
                    key=f"toggle_other_detections_{image_digest}",
                    on_click=_toggle_state,
                    args=(state_key,),
                )
    else:
        st.info(
            f"Belum ada {object_name} yang terdeteksi. Coba gambar lain atau turunkan ambang keyakinan."
        )

    left, right = st.columns(2, gap="medium")
    with left:
        st.image(image, caption="Gambar asli", width="stretch")
    with right:
        st.image(
            annotated,
            caption=f"Lokasi {object_name} terdeteksi",
            width="stretch",
        )

    _render_html(
        f"""
        <div class="file-meta-bar">
          <div class="file-meta-name">Berkas aktif: <strong>{escape(file_name)}</strong></div>
          <div class="file-meta-chips">
            <span class="meta-chip">{width} × {height} px</span>
            <span class="meta-chip">{size_kb}</span>
            <span class="meta-chip">Ambang: {confidence:.0%}</span>
            <span class="meta-chip">{elapsed_ms:.0f} ms</span>
          </div>
        </div>
        """
    )


def main() -> None:
    inject_custom_css()
    confidence = render_sidebar()
    render_overview()

    st.subheader("Deteksi Rambu")
    _, _, checkpoint_error, _ = get_checkpoint_state()
    if checkpoint_error:
        st.warning(checkpoint_error)

    upload_tab, camera_tab = st.tabs([":material/upload_file: Unggah gambar", ":material/photo_camera: Ambil foto"])
    with upload_tab:
        uploaded = st.file_uploader(
            "Pilih gambar rambu (JPG atau PNG, maks. 5 MB)",
            type=["jpg", "jpeg", "png"],
            help=f"Batas ukuran berkas {MAX_UPLOAD_BYTES // (1024 * 1024)} MB. Gambar yang sama akan diproses secara instan melalui cache.",
        )
    with camera_tab:
        camera = st.camera_input("Ambil foto rambu")

    selected = uploaded or camera
    if selected is None:
        st.info("Pilih gambar JPG/PNG atau ambil foto untuk memulai analisis.")
        return

    try:
        image, digest, file_name, file_size_bytes = _read_uploaded_with_cache(selected)
    except ValueError as exc:
        st.error(str(exc))
        return

    render_results(
        image,
        confidence,
        image_digest=digest,
        file_name=file_name,
        file_size_bytes=file_size_bytes,
    )


if __name__ == "__main__":
    main()
