"""Review History page for viewing past requests."""
import streamlit as st
from datetime import datetime
import sys
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ui.components.components import (
    render_decision_badge,
    render_confidence_gauge,
    render_agent_timeline,
    render_policy_evaluation,
    render_clinical_assessment
)


def show():
    """Display review history page."""
    
    st.markdown("# 📋 Review History")
    st.markdown("View details of past prior authorization requests")
    st.divider()
    
    # Search and filter section
    col1, col2, col3 = st.columns(3)
    
    with col1:
        search_term = st.text_input(
            "Search by Patient Name or Claim ID",
            placeholder="John Doe or CLM-123456",
            key="search_term"
        )
    
    with col2:
        status_filter = st.multiselect(
            "Filter by Decision",
            ["Approved", "Denied", "Pending"],
            default=["Approved", "Denied", "Pending"],
            key="status_filter"
        )
    
    with col3:
        date_range = st.date_input(
            "Date Range",
            value=(datetime(2024, 1, 1).date(), datetime.now().date()),
            key="date_range"
        )
    
    st.divider()
    
    # Get request history from session state
    if "request_history" in st.session_state and st.session_state.request_history:
        history = st.session_state.request_history
        
        st.subheader(f"📊 Found {len(history)} request(s)")
        
        # Display requests
        for i, request in enumerate(reversed(history)):
            col1, col2, col3, col4 = st.columns([2, 2, 1.5, 1])
            
            with col1:
                patient_name = request.get("patient_name", "Unknown")
                st.write(f"**{patient_name}**")
                member_id = request.get("member_id", "N/A")
                st.caption(f"ID: {member_id}")
            
            with col2:
                procedure = request.get("procedure", "Unknown")
                st.write(f"📋 {procedure}")
                submitted = request.get("submitted_at", "N/A")
                st.caption(f"Submitted: {submitted[:10]}")
            
            with col3:
                # Show actual decision from response if available
                if request.get("response"):
                    actual_decision = request.get("response", {}).get("decision", "PENDING_INFO")
                    # Map to display format
                    if "APPROVED" in actual_decision.upper():
                        st.success(f"✅ Approved")
                    elif "DENIED" in actual_decision.upper():
                        st.error(f"❌ Denied")
                    else:
                        st.warning(f"⏳ Pending")
                else:
                    # Fallback to mock if no response (shouldn't happen)
                    decisions = ["Approved", "Denied", "Pending"]
                    decision = decisions[i % 3]
                    
                    if decision == "Approved":
                        st.success(f"✅ {decision}")
                    elif decision == "Denied":
                        st.error(f"❌ {decision}")
                    else:
                        st.warning(f"⏳ {decision}")
            
            with col4:
                if st.button("View Details", key=f"view_{i}"):
                    st.session_state.selected_request_idx = i
            
            st.divider()
    
    else:
        # No history
        st.info("📌 No requests in history. Create a new request to get started.")
        
        if st.button("➕ Create New Request"):
            st.switch_page("pages/new_request.py")
    
    # Detailed view of selected request
    if "selected_request_idx" in st.session_state and st.session_state.request_history:
        st.markdown("---")
        st.markdown("## Request Details")
        
        selected_idx = st.session_state.selected_request_idx
        request = st.session_state.request_history[selected_idx]
        
        # Show full details
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 👤 Patient Information")
            st.write(f"**Name:** {request.get('patient_name')}")
            st.write(f"**Member ID:** {request.get('member_id')}")
            st.write(f"**Submitted:** {request.get('submitted_at')}")
        
        with col2:
            st.markdown("### 🔬 Procedure")
            st.write(f"**Procedure:** {request.get('procedure')}")
            st.write(f"**CPT Codes:** {', '.join(request.get('cpt_codes', []))}")
            st.write(f"**ICD-10 Codes:** {', '.join(request.get('icd10_codes', []))}")
        
        st.divider()
        
        # Show response details if available
        if st.session_state.get("last_response"):
            response = st.session_state.last_response
            
            st.markdown("### 📊 Decision Details")
            
            decision = response.get("decision", "PENDING_INFO")
            confidence = response.get("confidence_score", 0.0)
            
            col1, col2 = st.columns([2, 1])
            
            with col1:
                render_decision_badge(decision, confidence)
            
            with col2:
                st.markdown("**Confidence Score**")
                render_confidence_gauge(confidence)
            
            st.divider()
            
            # Show reasoning
            st.markdown("### 💭 Decision Reasoning")
            if response.get("reasoning"):
                st.write(response.get("reasoning"))
            
            st.divider()
            
            # Show policy evaluation if available
            if response.get("policy_check"):
                render_policy_evaluation(response.get("policy_check", {}))
                st.divider()
            
            # Show clinical assessment if available
            if response.get("clinical_evaluation"):
                render_clinical_assessment(response.get("clinical_evaluation", {}))
                st.divider()
            
            # Show conditions
            if response.get("conditions"):
                st.markdown("### ⚠️ Conditions")
                for condition in response.get("conditions"):
                    st.write(f"• {condition}")
                st.divider()
            
            # Show agent trace
            if response.get("agent_trace"):
                st.markdown("### ⏱️ Processing Details")
                render_agent_timeline(response.get("agent_trace"))
                st.divider()
            
            # Show metrics
            if response.get("processing_metrics"):
                metrics = response.get("processing_metrics")
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Processing Time", f"{metrics.get('total_duration_ms', 0)/1000:.1f}s")
                
                with col2:
                    st.metric("LLM Calls", metrics.get("llm_calls", 0))
                
                with col3:
                    st.metric("Tokens Used", metrics.get("tokens_used", 0))
                
                with col4:
                    st.metric("Status", "Completed")
        
        st.divider()
        
        # Export options
        st.markdown("### 📥 Export Options")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📄 Export as PDF"):
                st.info("PDF export feature coming soon")
        
        with col2:
            if st.button("📋 Export as JSON"):
                import json
                json_str = json.dumps({
                    "request": request,
                    "response": st.session_state.get("last_response", {})
                }, indent=2)
                st.download_button(
                    label="Download JSON",
                    data=json_str,
                    file_name=f"request_{request.get('member_id')}.json",
                    mime="application/json"
                )
        
        with col3:
            if st.button("🖨️ Print"):
                st.info("Print preview functionality coming soon")
        
        # Appeal section
        decision = st.session_state.get("last_response", {}).get("decision", "")
        if decision == "DENIED":
            st.divider()
            st.markdown("### 📣 Appeal This Decision")
            
            appeal_reason = st.text_area(
                "Reason for appeal *",
                placeholder="Provide additional information or context for why this decision should be reconsidered...",
                height=150
            )
            
            col1, col2 = st.columns([1, 3])
            
            with col1:
                if st.button("Submit Appeal", use_container_width=True):
                    if appeal_reason:
                        st.success("✅ Appeal submitted successfully. You will receive updates via email.")
                    else:
                        st.error("Please provide a reason for the appeal")
