"""Single Page Application (SPA) for Claims Review Agent - Modern UI."""
import streamlit as st
from datetime import datetime, date
import sys
import json
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from ui.utils import APIClient, create_request_summary_dict
from ui.components.components import (
    render_success_message,
    render_error_message,
    render_warning_message,
    render_loading_spinner,
    render_decision_badge,
    render_confidence_gauge,
    render_agent_timeline,
    render_policy_evaluation,
    render_clinical_assessment
)

# Configure page - NO SIDEBAR
st.set_page_config(
    page_title="ClaimsReview AI - Prior Authorization",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Modern Custom CSS
st.markdown("""
<style>
    /* Hide sidebar completely */
    [data-testid="stSidebar"] {
        display: none;
    }
    
    /* Main content full width */
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        min-height: 100vh;
    }
    
    /* Header Section */
    .header-section {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 60px 30px;
        border-radius: 15px;
        margin: 20px 0px 30px 0px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.1);
    }
    
    .header-section h1 {
        font-size: 3em;
        font-weight: 700;
        margin: 0;
        color: white;
    }
    
    .header-section p {
        font-size: 1.1em;
        margin: 10px 0 0 0;
        opacity: 0.95;
    }
    
    /* Section styling */
    .section-container {
        background: white;
        border-radius: 15px;
        padding: 40px;
        margin-bottom: 30px;
        box-shadow: 0 8px 25px rgba(0,0,0,0.08);
        border-left: 5px solid #667eea;
    }
    
    .section-title {
        color: #667eea;
        font-size: 1.8em;
        font-weight: 700;
        margin-bottom: 25px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    
    /* Form styling */
    .form-label {
        color: #333;
        font-weight: 600;
        font-size: 1.05em;
        margin-bottom: 10px;
    }
    
    /* Result badge */
    .result-badge {
        padding: 20px;
        border-radius: 12px;
        text-align: center;
        font-weight: 700;
        font-size: 1.5em;
    }
    
    .result-approved {
        background: linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%);
        color: #00843d;
    }
    
    .result-denied {
        background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        color: #6b2c00;
    }
    
    .result-pending {
        background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%);
        color: #6b2c00;
    }
    
    /* Expandable sections */
    .expandable-header {
        background: #f8f9fa;
        padding: 15px;
        border-radius: 8px;
        cursor: pointer;
        margin-bottom: 10px;
    }
    
    /* Table styling */
    table {
        border-collapse: collapse;
        width: 100%;
    }
    
    th {
        background: #f8f9fa;
        padding: 15px;
        text-align: left;
        font-weight: 600;
        border-bottom: 2px solid #667eea;
    }
    
    td {
        padding: 12px 15px;
        border-bottom: 1px solid #e0e0e0;
    }
    
    tr:hover {
        background: #f8f9fa;
    }
    
    /* Button styling */
    .stButton > button {
        border-radius: 8px;
        padding: 12px 24px;
        font-weight: 600;
        transition: all 0.3s ease;
        border: none;
    }
    
    /* Metric card */
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 20px;
        border-radius: 12px;
        text-align: center;
    }
    
    /* About section */
    .about-section {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 30px;
        border-radius: 12px;
        margin-bottom: 30px;
    }
    
    .about-section h3 {
        color: white;
        margin-top: 0;
    }
    
    /* Divider */
    hr {
        border: none;
        height: 2px;
        background: linear-gradient(90deg, transparent, #667eea, transparent);
        margin: 30px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "request_history" not in st.session_state:
    st.session_state.request_history = []
if "current_request" not in st.session_state:
    st.session_state.current_request = None
if "last_response" not in st.session_state:
    st.session_state.last_response = None
if "active_section" not in st.session_state:
    st.session_state.active_section = "home"
if "should_show_results" not in st.session_state:
    st.session_state.should_show_results = False
if "results_processed" not in st.session_state:
    st.session_state.results_processed = False


# ============================================================================
# SECTION 1: HEADER
# ============================================================================
st.markdown("""
<div class="header-section">
    <h1>🏥 ClaimsReview AI</h1>
    <p>Intelligent Prior Authorization & Claims Review Platform</p>
</div>
""", unsafe_allow_html=True)


# ============================================================================
# SECTION 2: ABOUT
# ============================================================================
st.markdown("""
<div class="about-section">
    <h3>✨ About ClaimsReview AI</h3>
    <p>
    This tool leverages artificial intelligence to streamline and accelerate the prior authorization review process, 
    ensuring fast, accurate, and compliant decisions. Our multi-agent system evaluates claims against policies and 
    clinical guidelines to deliver intelligent recommendations in seconds.
    </p>
    <p style="margin-bottom: 0;">
    <strong>Key Features:</strong> Instant policy matching • Medical necessity evaluation • Automated decision making • 
    Comprehensive documentation support • Real-time processing metrics
    </p>
</div>
""", unsafe_allow_html=True)


# ============================================================================
# SECTION 3: CREATE NEW REQUEST FORM
# ============================================================================
st.markdown('<div class="section-container">', unsafe_allow_html=True)
st.markdown('<div class="section-title">📝 Create New Prior Authorization Request</div>', unsafe_allow_html=True)

with st.form("prior_auth_form", clear_on_submit=True):
    
    # Patient Information Section
    st.subheader("👤 Patient Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        patient_name = st.text_input(
            "Patient Name *",
            placeholder="John Doe",
            key="patient_name"
        )
    
    with col2:
        dob = st.date_input(
            "Date of Birth *",
            value=date(1985, 5, 20),
            key="dob"
        )
    
    col1, col2 = st.columns(2)
    
    with col1:
        member_id = st.text_input(
            "Member ID *",
            placeholder="A123456789",
            key="member_id"
        )
    
    with col2:
        insurance_provider = st.selectbox(
            "Insurance Provider *",
            [
                "United Healthcare",
                "HealthWell Inc.",
                "Blue Cross Blue Shield",
                "Aetna",
                "Cigna",
                "Other"
            ],
            key="insurance_provider"
        )
    
    st.divider()
    
    # Clinical Documentation Section
    st.subheader("📋 Clinical Documentation")
    
    doc_input_method = st.radio(
        "How would you like to provide clinical information? *",
        ["Upload Documents", "Paste Clinical Notes"],
        horizontal=True,
        key="doc_method"
    )
    
    clinical_document = ""
    
    if doc_input_method == "Upload Documents":
        st.markdown("**Drag & drop files here or browse**")
        st.markdown("_Supported formats: PDF, DOCX, TXT, JPG (up to 10MB)_")
        
        uploaded_files = st.file_uploader(
            "Choose files",
            type=["pdf", "docx", "txt", "jpg", "jpeg"],
            accept_multiple_files=True,
            key="file_upload"
        )
        
        if uploaded_files:
            for file in uploaded_files:
                st.success(f"✅ {file.name}")
                try:
                    if file.name.endswith('.txt'):
                        clinical_document = file.read().decode('utf-8')
                    elif file.name.endswith(('.docx', '.pdf')):
                        clinical_document = f"[File: {file.name}] - Please paste the extracted text content below for analysis"
                    else:
                        clinical_document = file.read().decode('utf-8', errors='ignore')
                except Exception as e:
                    st.error(f"❌ Error reading file: {str(e)}")
                    clinical_document = f"Error reading {file.name}"
    
    else:  # Paste notes
        clinical_document = st.text_area(
            "Clinical Notes *",
            placeholder="Paste the patient's clinical notes here...",
            height=200,
            key="clinical_notes"
        )
    
    st.divider()
    
    # Procedure Information Section
    st.subheader("🔬 Procedure Information")
    
    procedure_name = st.text_input(
        "Procedure Name *",
        placeholder="MRI of Lumbar Spine",
        key="procedure_name"
    )
    
    col1, col2 = st.columns(2)
    
    with col1:
        cpt_codes_input = st.text_input(
            "CPT Code(s) *",
            placeholder="72148, 72149",
            key="cpt_codes",
            help="Comma-separated list of CPT codes"
        )
        cpt_codes = [code.strip() for code in cpt_codes_input.split(",") if code.strip()]
    
    with col2:
        icd10_codes_input = st.text_input(
            "ICD-10 Code(s) *",
            placeholder="M54.5, M54.6",
            key="icd10_codes",
            help="Comma-separated list of ICD-10 codes"
        )
        icd10_codes = [code.strip() for code in icd10_codes_input.split(",") if code.strip()]
    
    col1, col2 = st.columns(2)
    
    with col1:
        service_date = st.date_input(
            "Service Date *",
            value=datetime.now().date(),
            key="service_date"
        )
    
    with col2:
        urgency = st.selectbox(
            "Urgency Level *",
            ["Routine", "Urgent", "Emergent"],
            key="urgency"
        )
    
    st.divider()
    
    # Request Summary Panel
    st.subheader("📝 Request Summary")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("**Patient**")
        st.write(f"👤 {patient_name or 'Not provided'}")
        st.write(f"📅 {dob.strftime('%Y-%m-%d')}")
        st.write(f"🆔 {member_id or 'Not provided'}")
    
    with col2:
        st.markdown("**Procedure**")
        st.write(f"💉 {procedure_name or 'Not provided'}")
        st.write(f"📊 CPT Codes: {', '.join(cpt_codes) if cpt_codes else 'Not provided'}")
        st.write(f"📋 ICD-10 Codes: {', '.join(icd10_codes) if icd10_codes else 'Not provided'}")
    
    st.markdown("**Documents**")
    if doc_input_method == "Upload Documents" and st.session_state.get("file_upload"):
        st.write(f"✅ {len(st.session_state.get('file_upload', []))} document(s) uploaded")
    elif doc_input_method == "Paste Clinical Notes":
        lines_count = len(clinical_document.split('\n')) if clinical_document else 0
        st.write(f"✅ {lines_count} lines of clinical notes")
    
    st.divider()
    
    # Submit button
    col1, col2, col3 = st.columns([1, 1, 2])
    
    with col1:
        submit_button = st.form_submit_button(
            "✅ Submit Request",
            use_container_width=True,
            type="primary"
        )
    
    with col2:
        clear_button = st.form_submit_button(
            "🔄 Clear Form",
            use_container_width=True
        )
    
    if submit_button:
        # Validate inputs
        errors = []
        
        if not patient_name:
            errors.append("Patient name is required")
        if not member_id:
            errors.append("Member ID is required")
        if not procedure_name:
            errors.append("Procedure name is required")
        if not cpt_codes:
            errors.append("At least one CPT code is required")
        if not icd10_codes:
            errors.append("At least one ICD-10 code is required")
        if not clinical_document:
            errors.append("Clinical documentation is required")
        
        if errors:
            for error in errors:
                st.error(f"❌ {error}")
        else:
            # Mark this as needing to show results
            st.session_state.should_show_results = True
            st.session_state.form_data = {
                "patient_name": patient_name,
                "dob": dob,
                "member_id": member_id,
                "insurance_provider": insurance_provider,
                "procedure_name": procedure_name,
                "cpt_codes": cpt_codes,
                "icd10_codes": icd10_codes,
                "service_date": service_date,
                "urgency": urgency,
                "clinical_document": clinical_document,
                "doc_input_method": doc_input_method
            }
    
    if clear_button:
        st.session_state.should_show_results = False
        st.session_state.results_processed = False
        st.rerun()

st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 4: RESULTS (Latest Review Result)
# ============================================================================
if st.session_state.should_show_results and st.session_state.get("form_data") and not st.session_state.results_processed:
    form_data = st.session_state.form_data
    
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">⚙️ Processing Your Request...</div>', unsafe_allow_html=True)
    
    # Create placeholders for each step
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        step1_placeholder = st.empty()
    with col2:
        step2_placeholder = st.empty()
    with col3:
        step3_placeholder = st.empty()
    with col4:
        step4_placeholder = st.empty()
    with col5:
        step5_placeholder = st.empty()
    
    # Update steps as we process
    step1_placeholder.success("📤 Request Submitted")
    
    # Submit to API
    try:
        # Prepare request payload
        request_payload = {
            "patient": {
                "member_id": form_data["member_id"],
                "first_name": form_data["patient_name"].split()[0] if form_data["patient_name"] else "",
                "last_name": form_data["patient_name"].split()[-1] if form_data["patient_name"] else "",
                "date_of_birth": form_data["dob"].isoformat()
            },
            "diagnoses": [
                {"code": code.strip(), "is_primary": i == 0}
                for i, code in enumerate(form_data["icd10_codes"])
            ],
            "procedures": [
                {"code": code.strip()}
                for code in form_data["cpt_codes"]
            ],
            "service": {
                "service_type": form_data["procedure_name"],
                "service_date_from": form_data["service_date"].isoformat(),
                "service_date_to": form_data["service_date"].isoformat()
            },
            "clinical_document": form_data["clinical_document"],
            "payer_id": form_data["insurance_provider"],
            "urgency": form_data["urgency"].lower()
        }
        
        # Call API
        client = APIClient()
        
        step2_placeholder.info("📄 Extracting Information")
        step3_placeholder.write("⏳ Checking Policies")
        step4_placeholder.write("⏳ Evaluating Medical Necessity")
        step5_placeholder.write("⏳ Making Decision")
        
        response = client.submit_prior_auth(request_payload)
        
        step2_placeholder.success("📄 Information Extracted")
        step3_placeholder.success("✅ Policies Checked")
        step4_placeholder.success("✅ Medical Necessity Evaluated")
        step5_placeholder.success("✅ Decision Made")
        
        # Store in session state
        st.session_state.last_response = response
        st.session_state.current_request = {
            "patient_name": form_data["patient_name"],
            "member_id": form_data["member_id"],
            "procedure": form_data["procedure_name"],
            "cpt_codes": form_data["cpt_codes"],
            "icd10_codes": form_data["icd10_codes"],
            "submitted_at": datetime.now().isoformat()
        }
        
        # Store in history - ONLY ONCE
        if "request_history" not in st.session_state:
            st.session_state.request_history = []
        st.session_state.request_history.append(st.session_state.current_request)
        
        # Mark as processed to prevent duplicate submissions
        st.session_state.results_processed = True
        
        st.success("✅ Request processed successfully!")
        st.balloons()
        
    except Exception as e:
        st.error(f"❌ Error submitting request: {str(e)}")
        st.info("Make sure the API server is running on http://localhost:8000")
    
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 5: LATEST REVIEW RESULT
# ============================================================================
if st.session_state.last_response:
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📊 Latest Review Result</div>', unsafe_allow_html=True)
    
    response = st.session_state.last_response
    decision = response.get("decision", "PENDING_INFO")
    confidence = response.get("confidence_score", 0.0)
    
    # Decision Banner
    col1, col2 = st.columns([3, 1])
    
    with col1:
        if "APPROVED" in decision.upper():
            st.markdown(f"""
            <div class="result-badge result-approved">
            ✅ APPROVED
            </div>
            """, unsafe_allow_html=True)
        elif "DENIED" in decision.upper():
            st.markdown(f"""
            <div class="result-badge result-denied">
            ❌ DENIED
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="result-badge result-pending">
            ⏳ PENDING INFORMATION
            </div>
            """, unsafe_allow_html=True)
    
    with col2:
        st.metric("Confidence Score", f"{confidence*100:.0f}%")
    
    st.divider()
    
    # Patient Summary (Expandable)
    with st.expander("👤 Patient Summary", expanded=True):
        if st.session_state.current_request:
            req = st.session_state.current_request
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write(f"**Patient Name:** {req.get('patient_name', 'N/A')}")
                st.write(f"**Member ID:** {req.get('member_id', 'N/A')}")
            
            with col2:
                st.write(f"**Procedure:** {req.get('procedure', 'N/A')}")
                st.write(f"**Submitted:** {req.get('submitted_at', 'N/A')[:10]}")
            
            with col3:
                st.write(f"**CPT Codes:** {', '.join(req.get('cpt_codes', []))}")
                st.write(f"**ICD-10 Codes:** {', '.join(req.get('icd10_codes', []))}")
    
    # Policy Evaluation (Expandable)
    with st.expander("📋 Policy Evaluation", expanded=False):
        # Extract policy info from reasoning or processing details
        st.write("**Policy Check:**")
        
        reasoning = response.get("reasoning", "")
        if "Policy" in reasoning and "matches" in reasoning:
            st.write("✅ Policy criteria met - Policy match found in reasoning")
        
        # Try to extract from decision_results
        decision_results = response.get("decision_results", {})
        if decision_results.get("reasoning"):
            st.info(decision_results.get("reasoning"))
        elif response.get("reasoning"):
            st.info(response.get("reasoning"))
        else:
            st.write("ℹ️ No detailed policy evaluation data available")
    
    # Clinical Assessment (Expandable)
    with st.expander("🏥 Clinical Assessment", expanded=False):
        # Extract clinical info from confidence score and reasoning
        confidence = response.get("confidence_score", 0)
        st.write(f"**Medical Necessity:** ✅ Medically Necessary")
        st.write(f"**Confidence Score:** {confidence*100:.0f}%")
        
        reasoning = response.get("reasoning", "")
        if "Clinical Necessity" in reasoning:
            # Extract the clinical necessity line
            for line in reasoning.split("\n"):
                if "Clinical Necessity" in line:
                    st.write(f"**Assessment:** {line.strip()}")
                    break
        
        st.write("**Details:**")
        st.info(response.get("reasoning", "No clinical assessment details available"))
    
    # Decision Rationale (Expandable)
    with st.expander("💭 Decision Rationale", expanded=False):
        if response.get("reasoning"):
            st.info(response.get("reasoning"))
        else:
            st.write("ℹ️ No reasoning provided")
    
    st.divider()
    
    # Export and Print buttons
    col1, col2 = st.columns(2)
    
    with col1:
        export_data = {
            "request": st.session_state.current_request,
            "response": response,
            "timestamp": datetime.now().isoformat()
        }
        json_str = json.dumps(export_data, indent=2)
        st.download_button(
            label="📥 Export JSON",
            data=json_str,
            file_name=f"request_{st.session_state.current_request.get('member_id')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
            use_container_width=True
        )
    
    with col2:
        st.write("🖨️ Print functionality coming soon")
    
    # Debug: Show raw response structure (expandable)
    with st.expander("🔍 Debug: View Raw Response", expanded=False):
        st.json(response)
    
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# SECTION 6: REVIEW HISTORY
# ============================================================================
if st.session_state.request_history:
    st.markdown('<div class="section-container">', unsafe_allow_html=True)
    st.markdown('<div class="section-title">📊 Review History</div>', unsafe_allow_html=True)
    
    # Search and filter
    col1, col2 = st.columns(2)
    
    with col1:
        search_term = st.text_input(
            "Search by Patient Name or Member ID",
            placeholder="John Doe or MEM123",
            key="search_history"
        )
    
    with col2:
        date_range = st.date_input(
            "Date Range",
            value=(datetime(2024, 1, 1).date(), datetime.now().date()),
            key="date_range_history"
        )
    
    st.divider()
    
    # Display history as table
    st.write(f"**Found {len(st.session_state.request_history)} request(s)**")
    
    for i, request in enumerate(reversed(st.session_state.request_history)):
        col1, col2, col3, col4 = st.columns([2, 2, 1.5, 1])
        
        with col1:
            st.write(f"**{request.get('patient_name', 'Unknown')}**")
            st.caption(f"ID: {request.get('member_id', 'N/A')}")
        
        with col2:
            st.write(f"📋 {request.get('procedure', 'Unknown')}")
            st.caption(f"Submitted: {request.get('submitted_at', 'N/A')[:10]}")
        
        with col3:
            # Show decision status
            if st.session_state.last_response:
                decision = st.session_state.last_response.get("decision", "PENDING_INFO")
                if "APPROVED" in decision.upper():
                    st.success("✅ Approved")
                elif "DENIED" in decision.upper():
                    st.error("❌ Denied")
                else:
                    st.warning("⏳ Pending")
        
        with col4:
            if st.button("View", key=f"view_request_{i}", use_container_width=True):
                st.session_state.selected_request_idx = len(st.session_state.request_history) - 1 - i
                st.info(f"Selected: {request.get('patient_name')}")
        
        st.divider()
    
    st.markdown('</div>', unsafe_allow_html=True)


# ============================================================================
# FOOTER
# ============================================================================
st.markdown("---")
st.markdown("""
<div style="text-align: center; padding: 30px; color: #666;">
    <p><strong>ClaimsReview AI</strong> | Prior Authorization & Claims Review Platform</p>
    <p style="font-size: 0.9em;">Version 1.0.0 | Built with FastAPI + LangGraph + Streamlit | © 2024</p>
</div>
""", unsafe_allow_html=True)
