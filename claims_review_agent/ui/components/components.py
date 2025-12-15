"""Reusable Streamlit components for Claims Review UI."""
import streamlit as st
from datetime import datetime
from typing import Optional, Dict, Any, List
import plotly.graph_objects as go
import plotly.express as px

from utils import (
    get_decision_color,
    get_decision_emoji,
    get_agent_status_emoji,
    format_duration,
    format_confidence
)


def render_metric_card(label: str, value: str, unit: str = "", icon: str = "📊"):
    """Render a metric card.
    
    Args:
        label: Metric label
        value: Metric value
        unit: Unit of measurement
        icon: Emoji icon
    """
    col = st.container()
    with col:
        st.markdown(f"""
        <div style="background-color: #f8f9fa; padding: 20px; border-radius: 10px; 
                    border-left: 4px solid #0066cc; text-align: center;">
            <p style="font-size: 24px; margin: 0;">{icon}</p>
            <p style="font-size: 28px; font-weight: bold; margin: 5px 0;">{value}</p>
            <p style="font-size: 14px; color: #666; margin: 0;">{label}</p>
            {f'<p style="font-size: 12px; color: #999; margin: 0;">{unit}</p>' if unit else ''}
        </div>
        """, unsafe_allow_html=True)


def render_decision_badge(decision: str, confidence: Optional[float] = None):
    """Render a decision badge.
    
    Args:
        decision: Decision text (APPROVED, DENIED, PENDING_INFO)
        confidence: Confidence score (0.0 - 1.0)
    """
    color = get_decision_color(decision)
    emoji = get_decision_emoji(decision)
    
    col1, col2 = st.columns([2, 1] if confidence else [1, 0])
    
    with col1:
        st.markdown(f"""
        <div style="background-color: {color}20; border-left: 4px solid {color}; 
                    padding: 15px; border-radius: 8px;">
            <p style="font-size: 20px; font-weight: bold; color: {color}; margin: 0;">
                {emoji} {decision}
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    if confidence is not None:
        with col2:
            st.metric("Confidence", format_confidence(confidence))


def render_confidence_gauge(confidence: float):
    """Render a confidence gauge chart.
    
    Args:
        confidence: Confidence score (0.0 - 1.0)
    """
    # Ensure confidence is a valid float
    try:
        confidence = float(confidence) if confidence else 0.0
    except (TypeError, ValueError):
        confidence = 0.0
    
    # Clamp between 0 and 1
    confidence = max(0.0, min(1.0, confidence))
    percentage = confidence * 100
    
    # Create simple gauge using metric instead of plotly
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Confidence %", f"{percentage:.1f}%")
    with col2:
        # Color coded confidence level
        if confidence >= 0.8:
            st.success("High Confidence ✅")
        elif confidence >= 0.6:
            st.info("Medium Confidence ⚠️")
        else:
            st.warning("Low Confidence ❌")


def render_agent_timeline(trace: List[Dict[str, Any]]):
    """Render agent processing timeline.
    
    Args:
        trace: List of agent trace entries
    """
    st.subheader("⏱️ Processing Timeline")
    
    for i, entry in enumerate(trace):
        col1, col2, col3, col4 = st.columns([1, 3, 2, 2])
        
        with col1:
            st.markdown(f"<div style='text-align: center; font-size: 20px;'>{entry.get('emoji', '⚪')}</div>", unsafe_allow_html=True)
        
        with col2:
            agent_name = entry.get('agent', 'Unknown')
            status = entry.get('status', 'unknown').lower()
            st.markdown(f"**{agent_name}**  \n_{status.capitalize()}_")
        
        with col3:
            st.write(f"⏱️ {entry.get('duration', 'N/A')}")
        
        with col4:
            tokens = entry.get('tokens', 0)
            st.write(f"🔤 {tokens} tokens")
        
        if entry.get('error'):
            st.error(f"Error: {entry.get('error')}")
        
        if i < len(trace) - 1:
            st.divider()


def render_policy_evaluation(policy_data: Dict[str, Any]):
    """Render policy evaluation details.
    
    Args:
        policy_data: Policy check summary data
    """
    st.subheader("📋 Policy Evaluation")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Policy", policy_data.get("policy_id", "N/A"))
        st.metric("Coverage Status", "✅ Covered" if policy_data.get("is_covered") else "❌ Not Covered")
        st.metric("Prior Auth Required", "Yes" if policy_data.get("requires_prior_auth") else "No")
    
    with col2:
        criteria_met = policy_data.get("criteria_met", 0)
        criteria_total = policy_data.get("criteria_total", 0)
        percentage = (criteria_met / criteria_total * 100) if criteria_total > 0 else 0
        
        st.metric("Criteria Met", f"{criteria_met}/{criteria_total} ({percentage:.0f}%)")
        
        if policy_data.get("exclusions_found"):
            st.warning(f"⚠️ Exclusions Found: {', '.join(policy_data.get('exclusions_found', []))}")


def render_clinical_assessment(clinical_data: Dict[str, Any]):
    """Render clinical assessment details.
    
    Args:
        clinical_data: Clinical evaluation summary data
    """
    st.subheader("🏥 Clinical Assessment")
    
    is_necessary = clinical_data.get("is_medically_necessary", False)
    confidence = clinical_data.get("confidence_score", 0.0)
    
    col1, col2 = st.columns(2)
    
    with col1:
        status = "✅ Medically Necessary" if is_necessary else "❌ Not Medically Necessary"
        st.write(f"**Medical Necessity:** {status}")
        
        rationale = clinical_data.get("rationale_summary", "No rationale provided")
        st.write(f"**Rationale:**  \n{rationale}")
    
    with col2:
        render_confidence_gauge(confidence)
    
    if clinical_data.get("guidelines_referenced"):
        st.write("**Guidelines Referenced:**")
        for guideline in clinical_data.get("guidelines_referenced", []):
            st.write(f"• {guideline}")
    
    alternatives = clinical_data.get("alternatives_considered", 0)
    if alternatives > 0:
        st.write(f"**Alternatives Considered:** {alternatives}")


def render_patient_summary(extraction_data: Dict[str, Any], patient_data: Dict[str, Any]):
    """Render patient information summary.
    
    Args:
        extraction_data: Extraction summary from response
        patient_data: Patient information dict
    """
    st.subheader("👤 Patient Summary")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write(f"**Name:** {patient_data.get('name', 'N/A')}")
        st.write(f"**Member ID:** {patient_data.get('member_id', 'N/A')}")
        st.write(f"**DOB:** {patient_data.get('dob', 'N/A')}")
    
    with col2:
        st.write(f"**Insurance Provider:** {patient_data.get('insurance', 'N/A')}")
        if patient_data.get('medical_history'):
            st.write(f"**Medical History:**  \n{patient_data.get('medical_history')}")


def render_extracted_information(extraction_data: Dict[str, Any]):
    """Render extracted information from document.
    
    Args:
        extraction_data: Extraction summary from response
    """
    st.subheader("📄 Extracted Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Patient Identified", "✅ Yes" if extraction_data.get("patient_identified") else "❌ No")
        st.metric("Diagnoses Found", extraction_data.get("diagnosis_count", 0))
    
    with col2:
        st.metric("Provider Identified", "✅ Yes" if extraction_data.get("provider_identified") else "❌ No")
        st.metric("Procedures Found", extraction_data.get("procedure_count", 0))
    
    if extraction_data.get("clinical_notes_found"):
        st.success("✅ Clinical notes found in document")


def render_procedure_info(procedure_name: str, cpt_codes: List[str], icd10_codes: List[str]):
    """Render procedure information card.
    
    Args:
        procedure_name: Name of procedure
        cpt_codes: List of CPT codes
        icd10_codes: List of ICD-10 codes
    """
    st.subheader("🔬 Requested Procedure")
    
    st.write(f"**Procedure:** {procedure_name}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**CPT Codes:**")
        for code in cpt_codes:
            st.write(f"• `{code}`")
    
    with col2:
        st.write("**ICD-10 Codes:**")
        for code in icd10_codes:
            st.write(f"• `{code}`")


def render_form_field(
    field_type: str,
    label: str,
    key: str,
    required: bool = True,
    options: Optional[List[str]] = None,
    placeholder: Optional[str] = None,
    value: Optional[str] = None
):
    """Render a form field based on type.
    
    Args:
        field_type: Type of field (text, number, date, select, textarea)
        label: Field label
        key: Session state key
        required: Whether field is required
        options: Options for select field
        placeholder: Placeholder text
        value: Initial value
    """
    label_text = f"{label}" + (" *" if required else "")
    
    if field_type == "text":
        return st.text_input(label_text, placeholder=placeholder, key=key, value=value or "")
    elif field_type == "email":
        return st.text_input(label_text, placeholder=placeholder, key=key, type="password" if "password" in key else "default")
    elif field_type == "number":
        return st.number_input(label_text, key=key, value=int(value) if value else 0)
    elif field_type == "date":
        return st.date_input(label_text, key=key)
    elif field_type == "select":
        return st.selectbox(label_text, options or [], key=key)
    elif field_type == "multiselect":
        return st.multiselect(label_text, options or [], key=key)
    elif field_type == "textarea":
        return st.text_area(label_text, placeholder=placeholder, key=key, value=value or "", height=150)
    elif field_type == "file":
        return st.file_uploader(label_text, key=key)
    else:
        st.warning(f"Unknown field type: {field_type}")
        return None


def render_loading_spinner(message: str = "Processing your request..."):
    """Show loading spinner with message.
    
    Args:
        message: Loading message to display
    """
    with st.spinner(message):
        return None


def render_success_message(message: str, title: str = "Success"):
    """Render success message.
    
    Args:
        message: Message text
        title: Message title
    """
    st.success(f"✅ {title}: {message}")


def render_error_message(message: str, title: str = "Error"):
    """Render error message.
    
    Args:
        message: Message text
        title: Message title
    """
    st.error(f"❌ {title}: {message}")


def render_warning_message(message: str, title: str = "Warning"):
    """Render warning message.
    
    Args:
        message: Message text
        title: Message title
    """
    st.warning(f"⚠️ {title}: {message}")


def render_info_message(message: str, title: str = "Info"):
    """Render info message.
    
    Args:
        message: Message text
        title: Message title
    """
    st.info(f"ℹ️ {title}: {message}")
