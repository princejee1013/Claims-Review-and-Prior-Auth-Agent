"""Dashboard page for Claims Review Agent."""
import streamlit as st
from datetime import datetime
import sys
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ui.utils import APIClient, MockDashboardMetrics, format_duration
from ui.components.components import (
    render_metric_card,
    render_agent_timeline,
    render_extracted_information,
    render_procedure_info,
    render_info_message
)


def show():
    """Display dashboard page."""
    
    st.markdown("# 📊 Dashboard")
    st.markdown("Monitor and track prior authorization requests")
    st.divider()
    
    # Get metrics
    metrics = MockDashboardMetrics.get_metrics()
    
    # Display top metrics
    st.subheader("📈 Key Metrics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Pending Reviews",
            metrics["pending_reviews"],
            delta="2 this week",
            delta_color="inverse"
        )
    
    with col2:
        st.metric(
            "Approved Today",
            metrics["approved_today"],
            delta="+5 from yesterday",
            delta_color="off"
        )
    
    with col3:
        st.metric(
            "Denied Today",
            metrics["denied_today"],
            delta="-1 from yesterday",
            delta_color="off"
        )
    
    with col4:
        avg_time = format_duration(metrics["avg_processing_time_seconds"] * 1000)
        st.metric(
            "Avg Processing Time",
            avg_time,
            delta="5% faster",
            delta_color="off"
        )
    
    st.divider()
    
    # Current request workflow section
    if st.session_state.last_response:
        st.subheader("⚙️ Current Request Workflow")
        
        response = st.session_state.last_response
        request_id = response.get("request_id", "N/A")
        
        st.markdown(f"**Request ID:** `{request_id}`")
        
        # Show agent timeline
        agent_trace = response.get("agent_trace", [])
        if agent_trace:
            # Create visual pipeline
            col1, col2, col3, col4, col5 = st.columns(5)
            
            stage_names = ["Document\nExtraction", "Policy\nCheck", "Clinical\nEvaluation", "Decision\nMaking", "Complete"]
            stage_statuses = []
            
            # Extract status from trace
            for i, stage in enumerate(stage_names):
                if i < len(agent_trace):
                    status = agent_trace[i].get("status", "pending")
                    emoji = "✅" if status == "completed" else "⏳" if status == "processing" else "❌"
                else:
                    emoji = "⚪"
                stage_statuses.append(emoji)
            
            # Display stages
            for i, (col, stage, emoji) in enumerate(zip([col1, col2, col3, col4, col5], stage_names, stage_statuses)):
                with col:
                    st.markdown(f"""
                    <div style="text-align: center; padding: 20px; background-color: #f0f4f8; border-radius: 10px;">
                        <div style="font-size: 30px; margin-bottom: 10px;">{emoji}</div>
                        <div style="font-size: 12px; font-weight: bold;">{stage}</div>
                    </div>
                    """, unsafe_allow_html=True)
            
            st.divider()
            
            # Show detailed timeline
            st.markdown("**Processing Timeline:**")
            render_agent_timeline(agent_trace)
        
        st.divider()
        
        # Show document extraction results
        st.subheader("📄 Input Document Analysis")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("**Input Document**")
            st.markdown("""
            <div style="background-color: #d4e4f7; padding: 80px; border-radius: 10px; text-align: center;">
                <div style="font-size: 40px; margin-bottom: 20px;">📄</div>
                <div style="font-size: 14px; color: #666;">Clinical Document</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown("**Extracted Information**")
            extraction = response.get("extraction", {})
            render_extracted_information(extraction)
            
            # Show patient summary if available
            patient_info = {
                "name": "John Doe",
                "member_id": "MB123456789",
                "dob": "1985-05-20",
                "insurance": "HealthWell Inc."
            }
            
            st.markdown("**Patient Details**")
            st.write(f"**Name:** {patient_info['name']}")
            st.write(f"**DOB:** {patient_info['dob']}")
            st.write(f"**Member ID:** {patient_info['member_id']}")
            st.write(f"**Insurance:** {patient_info['insurance']}")
        
        st.divider()
        
        # Show procedure info
        st.subheader("🔬 Requested Procedure")
        
        cpt_codes = ["72148"]
        icd10_codes = ["M54.5"]
        procedure_name = "MRI of Lumbar Spine"
        
        render_procedure_info(procedure_name, cpt_codes, icd10_codes)
        
        # Show policy match results
        st.markdown("**Policy Match Results**")
        policy_data = response.get("policy_check", {})
        
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Policy ID:** {policy_data.get('policy_id', 'P-LS-001')}")
            criteria_met = policy_data.get("criteria_met", 1)
            criteria_total = policy_data.get("criteria_total", 1)
            st.write(f"**Criteria Met:** {criteria_met}/{criteria_total}")
            
            # Show badge
            st.markdown("""
            <span style="background-color: #d1fae5; color: #065f46; padding: 5px 10px; 
                         border-radius: 5px; font-size: 12px; font-weight: bold;">✅ Criteria Met</span>
            """, unsafe_allow_html=True)
        
        with col2:
            st.write(f"**Policy Name:** {policy_data.get('policy_name', 'Spine Imaging Policy')}")
            is_covered = policy_data.get("is_covered", True)
            st.write(f"**Coverage Status:** {'✅ Covered' if is_covered else '❌ Not Covered'}")
            
            if policy_data.get("exclusions_found"):
                st.warning(f"⚠️ Flagged for Review")
    
    else:
        # No current request
        st.info("📌 No active requests. Start by creating a new prior authorization request.")
    
    # Summary stats
    st.divider()
    st.subheader("📊 Performance Summary")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Total Processed", f"{metrics['total_requests_processed']:,}")
    
    with col2:
        approval_rate = metrics["approval_rate"]
        st.metric("Approval Rate", f"{approval_rate*100:.1f}%")
    
    with col3:
        st.metric("Today's Volume", metrics["approved_today"] + metrics["denied_today"])
