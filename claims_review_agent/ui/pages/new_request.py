"""New Request page for submitting prior authorization requests."""
import streamlit as st
from datetime import datetime, date
import sys
import json
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ui.utils import APIClient, create_request_summary_dict
from ui.components.components import (
    render_success_message,
    render_error_message,
    render_warning_message,
    render_loading_spinner
)


def show():
    """Display new request form page."""
    
    st.markdown("# ➕ Create New Prior Authorization Request")
    st.markdown("Fill in the details below to submit a new request for review.")
    st.divider()
    
    # Create form
    with st.form("prior_auth_form"):
        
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
            st.markdown("_Supported formats: PDF, DOCX, JPG (up to 10MB)_")
            
            uploaded_files = st.file_uploader(
                "Choose files",
                type=["pdf", "docx", "txt", "jpg", "jpeg"],
                accept_multiple_files=True,
                key="file_upload"
            )
            
            if uploaded_files:
                for file in uploaded_files:
                    st.success(f"✅ {file.name}")
                    # Read actual file content
                    try:
                        if file.name.endswith('.txt'):
                            clinical_document = file.read().decode('utf-8')
                        elif file.name.endswith(('.docx', '.pdf')):
                            # For now, just note that we received these types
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
        if doc_input_method == "Upload Documents" and uploaded_files:
            for file in uploaded_files:
                st.write(f"✅ {file.name}")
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
        
        if clear_button:
            st.session_state.should_show_results = False
            st.rerun()
    
    # Process the form submission outside the form context
    if st.session_state.get("should_show_results"):
        st.session_state.should_show_results = False
        
        # Show processing flow
        st.markdown("---")
        st.subheader("⚙️ Processing Flow")
        
        # Create placeholders for each step
        steps_container = st.container()
        with steps_container:
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                step1 = st.empty()
            with col2:
                step2 = st.empty()
            with col3:
                step3 = st.empty()
            with col4:
                step4 = st.empty()
            with col5:
                step5 = st.empty()
        
        # Update steps as we process
        step1.success("📤 Request Submitted")
        
        # Submit to API
        try:
            # Prepare request payload
            request_payload = {
                "patient": {
                    "member_id": member_id,
                    "first_name": patient_name.split()[0] if patient_name else "",
                    "last_name": patient_name.split()[-1] if patient_name else "",
                    "date_of_birth": dob.isoformat()
                },
                "diagnoses": [
                    {"code": code.strip(), "is_primary": i == 0}
                    for i, code in enumerate(icd10_codes)
                ],
                "procedures": [
                    {"code": code.strip()}
                    for code in cpt_codes
                ],
                "service": {
                    "service_type": procedure_name,
                    "service_date_from": service_date.isoformat(),
                    "service_date_to": service_date.isoformat()
                },
                "clinical_document": clinical_document,
                "payer_id": insurance_provider,
                "urgency": urgency.lower()
            }
            
            # Call API
            client = APIClient()
            
            step2.info("📄 Extracting Information")
            step3.write("⏳ Checking Policies")
            step4.write("⏳ Evaluating Medical Necessity")
            step5.write("⏳ Making Decision")
            
            response = client.submit_prior_auth(request_payload)
            
            step2.success("📄 Information Extracted")
            step3.success("✅ Policies Checked")
            step4.success("✅ Medical Necessity Evaluated")
            step5.success("✅ Decision Made")
            
            # Store in session state
            st.session_state.last_response = response
            st.session_state.current_request = {
                "patient_name": patient_name,
                "member_id": member_id,
                "procedure": procedure_name,
                "cpt_codes": cpt_codes,
                "icd10_codes": icd10_codes,
                "submitted_at": datetime.now().isoformat()
            }
            
            # Store in history
            if "request_history" not in st.session_state:
                st.session_state.request_history = []
            st.session_state.request_history.append(st.session_state.current_request)
            
            st.success("✅ Request submitted successfully!")
            st.balloons()
            
            # Show decision
            decision = response.get("decision", "PENDING_INFO")
            confidence = response.get("confidence_score", 0.0)
            
            st.markdown("---")
            st.subheader("📊 Processing Result")
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                if decision == "APPROVED":
                    st.success(f"✅ **APPROVED** - Confidence: {confidence*100:.0f}%")
                elif decision == "DENIED":
                    st.error(f"❌ **DENIED** - Confidence: {confidence*100:.0f}%")
                else:
                    st.warning(f"⏳ **{decision}** - Confidence: {confidence*100:.0f}%")
            
            with col2:
                st.metric("Confidence Score", f"{confidence*100:.0f}%")
            
            st.divider()
            
            # Show detailed reasoning
            st.markdown("### 💭 Decision Details")
            
            if response.get("reasoning"):
                st.markdown("**Why this decision?**")
                st.info(response.get("reasoning"))
            
            # Show conditions if any
            if response.get("conditions") and len(response.get("conditions")) > 0:
                st.markdown("**Conditions of Approval:**")
                for condition in response.get("conditions"):
                    st.write(f"• {condition}")
            
            # Show required documentation
            if response.get("required_documentation") and len(response.get("required_documentation")) > 0:
                st.markdown("**⚠️ Additional Documentation Required:**")
                for doc in response.get("required_documentation"):
                    st.write(f"• {doc}")
            else:
                if decision == "APPROVED":
                    st.success("✅ All required documentation is sufficient")
            
            # Show next steps
            st.markdown("---")
            st.markdown("**Next Steps:**")
            
            if decision == "APPROVED":
                st.info("""
                1. ✅ Prior authorization approved
                2. 📧 Notification sent to provider and member
                3. 💾 Authorization details saved to system
                4. 🕐 Valid for 30 days from request date
                """)
            elif decision == "DENIED":
                st.error("""
                1. ❌ Request denied based on policy criteria
                2. 📧 Notification sent to provider and member
                3. 📋 Appeal instructions provided below
                4. 🔄 Can resubmit with additional documentation
                """)
            else:
                st.warning("""
                1. ⏳ Request pending additional information
                2. 📧 Requested items listed above
                3. 📞 Contact member/provider to obtain documents
                4. 🔄 Resubmit when documentation is available
                """)
            
            # Show logs section
            st.markdown("---")
            with st.expander("📋 Processing Logs (Click to expand)", expanded=False):
                try:
                    from pathlib import Path
                    log_dir = Path("output/logs")
                    
                    if log_dir.exists():
                        st.markdown("**Access Logs** (HTTP Request/Response)")
                        access_log = log_dir / "access.log"
                        if access_log.exists():
                            with open(access_log, 'r') as f:
                                logs = f.readlines()[-5:]  # Last 5 entries
                                st.code("".join(logs), language="json")
                        
                        st.markdown("**Transaction Logs** (Business Logic)")
                        trans_log = log_dir / "transaction.log"
                        if trans_log.exists():
                            with open(trans_log, 'r') as f:
                                logs = f.readlines()[-5:]  # Last 5 entries
                                st.code("".join(logs), language="json")
                        
                        st.markdown("**Debug Logs** (Agent Processing)")
                        debug_log = log_dir / "debug.log"
                        if debug_log.exists():
                            with open(debug_log, 'r') as f:
                                logs = f.readlines()[-10:]  # Last 10 entries
                                st.code("".join(logs), language="json")
                    else:
                        st.info("📂 Log files not yet created. They will appear after first request.")
                except Exception as log_err:
                    st.warning(f"Could not load logs: {str(log_err)}")
            
            # JSON Export section
            st.markdown("---")
            st.markdown("### 📥 Export Results")
            
            # Prepare comprehensive export data
            export_data = {
                "request_metadata": {
                    "submitted_at": st.session_state.current_request.get("submitted_at"),
                    "patient_name": st.session_state.current_request.get("patient_name"),
                    "member_id": st.session_state.current_request.get("member_id"),
                    "procedure": st.session_state.current_request.get("procedure"),
                },
                "clinical_data": {
                    "cpt_codes": st.session_state.current_request.get("cpt_codes", []),
                    "icd10_codes": st.session_state.current_request.get("icd10_codes", []),
                },
                "decision_results": response,
                "processing_details": {
                    "decision": response.get("decision"),
                    "confidence_score": response.get("confidence_score"),
                    "reasoning": response.get("reasoning"),
                    "conditions": response.get("conditions", []),
                    "required_documentation": response.get("required_documentation", []),
                },
                "metrics": {
                    "llm_calls": response.get("metrics", {}).get("llm_calls", 0),
                    "tokens_used": response.get("metrics", {}).get("tokens_used", 0),
                    "processing_time_ms": response.get("metrics", {}).get("processing_time_ms", 0),
                }
            }
            
            json_str = json.dumps(export_data, indent=2)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.download_button(
                    label="💾 Download as JSON",
                    data=json_str,
                    file_name=f"prior_auth_{st.session_state.current_request.get('patient_name', 'claim').replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json",
                    use_container_width=True
                )
            
            with col2:
                with st.expander("📋 View JSON"):
                    st.code(json_str, language="json")
        
        except Exception as e:
            st.error(f"❌ Error submitting request: {str(e)}")
            st.info("Make sure the API server is running on http://localhost:8000")


# Navigation buttons (completely outside form)
if st.session_state.get("last_response"):
    st.markdown("---")
    st.markdown("### 📌 Quick Navigation")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📊 View Dashboard", use_container_width=True):
            st.switch_page("pages/dashboard.py")
    
    with col2:
        if st.button("📋 View History", use_container_width=True):
            st.switch_page("pages/review_history.py")
    
    with col3:
        if st.button("➕ New Request", use_container_width=True):
            del st.session_state.last_response
            st.rerun()
