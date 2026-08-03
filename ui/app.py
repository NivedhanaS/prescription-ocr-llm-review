import sys
import uuid
sys.path.append(".")

import streamlit as st
from PIL import Image

from ingestion.document_ingestion import DocumentIngestionProvider
from preprocessing.image_preprocessor import ImagePreprocessor
from ocr.ocr_provider import OcrProvider
from extraction.extraction_provider import ExtractionModelProvider
from extraction.schema import ExtractedPrescription, Medication
from storage.review_store import ReviewStore
from storage.export_writer import ExportWriter


st.set_page_config(page_title="Prescription Reviewer", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

    #MainMenu, footer, .stDeployButton, [data-testid="stToolbar"] { visibility: hidden; }
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    [data-testid="stAppViewContainer"], .main { background-color: #FAFAF9 !important; }
    [data-testid="stSidebar"] { background-color: #FFFFFF !important; border-right: 1px solid #E4E2DF; }
    [data-testid="stSidebar"] * { color: #2B2A28 !important; }

    .main, .main p, .main span, .main div, .main label,
    .main h1, .main h2, .main h3, .main h4, .stMarkdown, .stCaption {
        color: #2B2A28 !important;
    }

    .hero {
        display: flex; align-items: baseline; gap: 10px;
        margin-bottom: 14px; padding-bottom: 10px; border-bottom: 2px solid #7A2E3A;
    }
    .hero h1 { color: #2B2A28 !important; font-size: 20px; font-weight: 700; margin: 0; }
    .hero p { color: #75726C !important; margin: 0; font-size: 12px; }

    .active-banner {
        background: #FAF4F0; border: 1px solid #E8C9CE; border-radius: 8px;
        padding: 10px 16px; margin-bottom: 14px; font-size: 13px;
        color: #7A2E3A !important; font-weight: 600;
    }

    .section-title {
        font-family: 'JetBrains Mono', monospace; font-size: 11px; letter-spacing: 1px;
        color: #75726C !important; text-transform: uppercase; font-weight: 600; margin-bottom: 10px;
        border-bottom: 1px solid #E4E2DF; padding-bottom: 6px;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF; border: 1px solid #E4E2DF !important; border-radius: 10px !important;
    }

    /* Buttons - force consistent styling in all states */
    .stButton>button, .stButton>button:visited, .stButton>button:active {
        border-radius: 6px !important; font-weight: 600 !important; font-size: 13px !important;
        padding: 0.5rem 1.2rem !important; border: 1px solid #D6D4D0 !important;
        background: #FFFFFF !important; color: #2B2A28 !important;
    }
    .stButton>button:hover { background: #F5F5F3 !important; border-color: #B8B6B1 !important; color: #2B2A28 !important; }
    .stButton>button[kind="primary"], .stButton>button[kind="primary"]:visited {
        background: #7A2E3A !important; border: none !important; color: #FFFFFF !important;
    }
    .stButton>button[kind="primary"]:hover { background: #632530 !important; color: #FFFFFF !important; }
    .stButton>button[kind="primary"]:focus { background: #7A2E3A !important; color: #FFFFFF !important; box-shadow: none !important; }
    .stButton>button:disabled { background: #F5F5F3 !important; color: #B8B6B1 !important; border-color: #E4E2DF !important; }

    .stTextInput input, .stTextArea textarea {
        border-radius: 6px !important; border: 1px solid #D6D4D0 !important;
        font-size: 13px !important; background-color: #FFFFFF !important; color: #2B2A28 !important;
    }
    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: #7A2E3A !important; box-shadow: 0 0 0 1px #7A2E3A !important;
    }
    .stTextInput label, .stTextArea label { color: #75726C !important; font-weight: 500 !important; font-size: 13px !important; }

    /* Themed alert box (replaces default blue st.info) */
    div[data-testid="stAlertContainer"] {
        background: #F5F5F3 !important; border: 1px solid #E4E2DF !important;
        border-left: 3px solid #7A2E3A !important; border-radius: 8px !important;
    }
    div[data-testid="stAlertContainer"] p { color: #2B2A28 !important; }

    /* Summary stat cards */
    .stat-card {
        background: #FFFFFF; border: 1px solid #E4E2DF; border-radius: 8px;
        padding: 12px 16px; text-align: center;
    }
    .stat-num { font-size: 22px; font-weight: 700; color: #2B2A28; }
    .stat-label { font-size: 11px; color: #75726C; text-transform: uppercase; letter-spacing: 0.5px; }



    .badge {
        font-family: 'JetBrains Mono', monospace; font-size: 10px; font-weight: 700;
        letter-spacing: 0.5px; padding: 4px 10px; border-radius: 4px; text-transform: uppercase;
        display: inline-block;
    }
    .badge-approved { background: #E5EFE7 !important; color: #3D6647 !important; }
    .badge-pending { background: #FAF1DE !important; color: #8A6014 !important; }
    .badge-rejected { background: #F7E5E5 !important; color: #A03B3B !important; }
    .badge-edited { background: #E5EAF0 !important; color: #395277 !important; }

</style>
""", unsafe_allow_html=True)


def clean(value):
    if value is None:
        return ""
    if str(value).strip().lower() == "null":
        return ""
    return str(value)


@st.cache_resource
def get_providers():
    return {
        "ingestion": DocumentIngestionProvider("fixtures"),
        "preprocessor": ImagePreprocessor(),
        "ocr": OcrProvider(),
        "extraction": ExtractionModelProvider(),
        "store": ReviewStore(),
        "export": ExportWriter(),
    }

providers = get_providers()

st.markdown("""
<div class="hero">
    <h1>Prescription Review Dashboard</h1>
</div>
""", unsafe_allow_html=True)

# --- Sidebar ---
st.sidebar.header("Documents")
docs = providers["ingestion"].list_documents()
doc_names = [d.name for d in docs]

selected_doc = None
if doc_names:
    selected_doc = st.sidebar.selectbox("Existing documents", doc_names)

st.sidebar.markdown("**Or upload a new one**")
uploaded_file = st.sidebar.file_uploader("Upload prescription image", type=["png", "jpg", "jpeg", "tif", "tiff"])
if uploaded_file is not None:
    save_path = f"fixtures/{uploaded_file.name}"
    with open(save_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    st.sidebar.success(f"Uploaded: {uploaded_file.name}")
    selected_doc = uploaded_file.name

if not doc_names and uploaded_file is None:
    st.sidebar.warning("No documents yet. Upload one to begin.")

if st.sidebar.button("Run extraction", disabled=(selected_doc is None), use_container_width=True):
    with st.spinner("Running OCR and extraction..."):
        image_path = providers["ingestion"].get_document_path(selected_doc)
        preprocessed = providers["preprocessor"].preprocess(str(image_path))
        ocr_result = providers["ocr"].extract_text(preprocessed)
        extraction_result = providers["extraction"].extract(ocr_result.text)

        record_id = str(uuid.uuid4())[:8]
        providers["store"].save_draft(
            record_id, selected_doc, extraction_result.data,
            extraction_result.model_name, extraction_result.latency_ms,
            ocr_result.text, ocr_result.average_confidence
        )
        st.session_state["current_record_id"] = record_id
        st.session_state["current_ocr_text"] = ocr_result.text
        st.session_state["current_ocr_confidence"] = f"{ocr_result.average_confidence}%"
        st.session_state["current_image_path"] = str(image_path)
        st.session_state["current_model"] = extraction_result.model_name
        st.session_state["current_latency"] = extraction_result.latency_ms
        st.session_state["view"] = "review"

st.session_state.setdefault("view", "review")
active_id = st.session_state.get("current_record_id")

# --- Summary stat cards ---
all_records_preview = providers["store"].get_all()
n_pending = sum(1 for r in all_records_preview if r["status"] == "pending")
n_approved = sum(1 for r in all_records_preview if r["status"] == "approved")
n_rejected = sum(1 for r in all_records_preview if r["status"] == "rejected")
n_edited = sum(1 for r in all_records_preview if r["status"] == "edited")

s1, s2, s3, s4 = st.columns(4)
for col, num, label in [(s1, n_pending, "Pending"), (s2, n_approved, "Approved"),
                          (s3, n_rejected, "Rejected"), (s4, n_edited, "Edited")]:
    with col:
        st.markdown(f'<div class="stat-card"><div class="stat-num">{num}</div><div class="stat-label">{label}</div></div>', unsafe_allow_html=True)

st.write("")

t1, t2, _ = st.columns([1, 1, 6])
with t1:
    if st.button("Review", type="primary" if st.session_state["view"] == "review" else "secondary", use_container_width=True):
        st.session_state["view"] = "review"
        st.rerun()
with t2:
    if st.button("History", type="primary" if st.session_state["view"] == "queue" else "secondary", use_container_width=True):
        st.session_state["view"] = "queue"
        st.rerun()

st.markdown('<hr style="margin-top:-8px; margin-bottom:20px; border-color:#E4E2DF;">', unsafe_allow_html=True)

# --- REVIEW VIEW ---
if st.session_state["view"] == "review":
    if not active_id:
        st.info("Select a document and click **Run extraction** in the sidebar, or open a record from History.")
    else:
        active_record = providers["store"].get_by_id(active_id)
        model = st.session_state.get("current_model", active_record.get("model_name", "N/A"))
        latency = st.session_state.get("current_latency", active_record.get("latency_ms", "N/A"))
        conf = st.session_state.get("current_ocr_confidence", "N/A")

        st.markdown(f"""
        <div class="active-banner">
            {active_record['status'].upper()} &nbsp;&mdash;&nbsp; {active_record['source_file']} (ID: {active_id})
            &nbsp;&bull;&nbsp; OCR confidence: {conf}%
            &nbsp;&bull;&nbsp; Model: {model}
            &nbsp;&bull;&nbsp; Runtime: {latency}ms
        </div>
        """, unsafe_allow_html=True)

        img_col, ocr_col = st.columns(2)
        with img_col:
            with st.container(border=True):
                st.markdown('<div class="section-title">&#128196; Source document</div>', unsafe_allow_html=True)
                st.image(Image.open(st.session_state["current_image_path"]), use_container_width=True)
        with ocr_col:
            with st.container(border=True):
                st.markdown('<div class="section-title">&#128221; OCR output</div>', unsafe_allow_html=True)
                st.text_area("OCR text", st.session_state.get("current_ocr_text", "(loaded from saved record)"), height=160, label_visibility="collapsed")

        with st.container(border=True):
            st.markdown('<div class="section-title">&#128100; Structured prescription draft</div>', unsafe_allow_html=True)

            data = ExtractedPrescription.model_validate_json(active_record["extracted_json"])

            c1, c2, c3 = st.columns(3)
            patient_name = c1.text_input("Patient", clean(data.patient_name))
            prescriber_name = c2.text_input("Prescriber", clean(data.prescriber_name))
            prescription_date = c3.text_input("Date", clean(data.prescription_date))

            st.markdown("**&#128138; Medications**", unsafe_allow_html=True)
            edited_meds = []
            for i, med in enumerate(data.medications or [Medication()]):
                with st.expander(f"Medication {i+1}: {clean(med.medication_name) or '(unnamed)'}", expanded=True):
                    m1, m2, m3, m4 = st.columns(4)
                    med_name = m1.text_input("Name", clean(med.medication_name), key=f"med_name_{i}")
                    dosage = m2.text_input("Dosage", clean(med.dosage), key=f"dosage_{i}")
                    unit = m3.text_input("Unit", clean(med.unit), key=f"unit_{i}")
                    frequency = m4.text_input("Frequency", clean(med.frequency), key=f"freq_{i}")
                    m5, m6 = st.columns(2)
                    route = m5.text_input("Route", clean(med.route), key=f"route_{i}")
                    duration = m6.text_input("Duration", clean(med.duration), key=f"duration_{i}")
                    instructions = st.text_input("Special instructions", clean(med.special_instructions), key=f"instr_{i}")
                    uncertainty = st.text_input("Uncertainty notes", clean(med.uncertainty_notes), key=f"uncert_{i}")

                    edited_meds.append(Medication(
                        medication_name=med_name or None, dosage=dosage or None, unit=unit or None,
                        frequency=frequency or None, route=route or None, duration=duration or None,
                        special_instructions=instructions or None, uncertainty_notes=uncertainty or None,
                    ))

            reviewer_notes = st.text_area("Reviewer notes (optional)", height=80)

            edited_data = ExtractedPrescription(
                patient_name=patient_name or None, prescriber_name=prescriber_name or None,
                prescription_date=prescription_date or None, medications=edited_meds,
            )

            def finish_review(status):
                """
                Save the reviewer's decision (approved/edited/rejected) along
                with any edits made to the fields, then clear the active record
                from session state so the app returns to its empty state.
                """
                providers["store"].update_review(active_record["record_id"], status, edited_data, reviewer_notes)
                for key in ["current_record_id", "current_image_path", "current_ocr_text",
                            "current_ocr_confidence", "current_model", "current_latency"]:
                    st.session_state.pop(key, None)

            b1, b2, b3 = st.columns(3)
            if b1.button("Approve", type="primary", use_container_width=True):
                finish_review("approved")
                st.rerun()
            if b2.button("Save edits", use_container_width=True):
                finish_review("edited")
                st.rerun()
            if b3.button("Reject", use_container_width=True):
                finish_review("rejected")
                st.rerun()

# --- HISTORY VIEW (table style) ---
elif st.session_state["view"] == "queue":
    all_records = providers["store"].get_all()

    exp_col1, exp_col2, _ = st.columns([1, 1, 4])
    with exp_col1:
        if all_records:
            st.download_button("Export JSON", providers["export"].to_json(all_records),
                file_name="reviewed_prescriptions.json", mime="application/json", use_container_width=True)
    with exp_col2:
        if all_records:
            st.download_button("Export CSV", providers["export"].to_csv(all_records),
                file_name="reviewed_prescriptions.csv", mime="text/csv", use_container_width=True)

    st.write("")

    if all_records:
        h1, h2, h3, h4 = st.columns([3, 2, 2, 1])
        h1.markdown('<div class="section-title" style="border:none; margin:0;">File</div>', unsafe_allow_html=True)
        h2.markdown('<div class="section-title" style="border:none; margin:0;">ID</div>', unsafe_allow_html=True)
        h3.markdown('<div class="section-title" style="border:none; margin:0;">Status</div>', unsafe_allow_html=True)
        h4.markdown('<div class="section-title" style="border:none; margin:0;"></div>', unsafe_allow_html=True)
        st.markdown('<hr style="margin-top:2px; margin-bottom:6px; border-color:#E4E2DF;">', unsafe_allow_html=True)

        for r in all_records:
            is_active = (r["record_id"] == active_id)
            row_bg = "background:#FAF4F0; border-radius:6px;" if is_active else ""

            c1, c2, c3, c4 = st.columns([3, 2, 2, 1])
            with c1:
                st.markdown(f'<div style="padding:8px 6px; {row_bg}">{r["source_file"]}</div>', unsafe_allow_html=True)
            with c2:
                st.markdown(f'<div style="padding:8px 6px; {row_bg} font-family:\'JetBrains Mono\',monospace; color:#A8A6A1; font-size:12px;">{r["record_id"]}</div>', unsafe_allow_html=True)
            with c3:
                st.markdown(f'<div style="padding:8px 6px; {row_bg}"><span class="badge badge-{r["status"]}">{r["status"]}</span></div>', unsafe_allow_html=True)
            with c4:
                label = "&#128065; Viewing" if is_active else "&#128065; Open"
                if st.button("Viewing" if is_active else "Open", key=f"open_{r['record_id']}", disabled=is_active, use_container_width=True):
                    image_path = providers["ingestion"].get_document_path(r["source_file"])
                    st.session_state["current_record_id"] = r["record_id"]
                    st.session_state["current_image_path"] = str(image_path)
                    st.session_state["current_ocr_text"] = r.get("ocr_text") or "(no OCR text stored for this record)"
                    st.session_state["current_ocr_confidence"] = f"{r.get('ocr_confidence')}%" if r.get("ocr_confidence") else "N/A"
                    st.session_state["view"] = "review"
                    st.rerun()
    else:
        st.caption("No records yet.")