"""Policy Rules page for viewing and managing policies."""
import streamlit as st
import pandas as pd
from datetime import datetime
import sys
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def show():
    """Display policy rules page."""
    
    st.markdown("# ⚖️ Policy Rules")
    st.markdown("View and manage authorization policies")
    st.divider()
    
    # Tab selection
    tab1, tab2, tab3 = st.tabs(["📋 Browse Policies", "🔍 Search", "📊 Analytics"])
    
    with tab1:
        st.subheader("Available Policies")
        
        # Mock policy data
        policies = [
            {
                "Policy ID": "P-LS-001",
                "Name": "Spine Imaging",
                "Category": "Orthopedic",
                "Coverage": "MRI, CT, X-ray",
                "Prior Auth Required": "Yes",
                "Status": "Active",
                "Updated": "2024-12-01"
            },
            {
                "Policy ID": "P-CARD-001",
                "Name": "Cardiology Services",
                "Category": "Cardiology",
                "Coverage": "Stress Test, Echo, Cath",
                "Prior Auth Required": "Yes",
                "Status": "Active",
                "Updated": "2024-11-15"
            },
            {
                "Policy ID": "P-MH-001",
                "Name": "Mental Health",
                "Category": "Behavioral Health",
                "Coverage": "Therapy, Counseling",
                "Prior Auth Required": "No",
                "Status": "Active",
                "Updated": "2024-10-20"
            },
            {
                "Policy ID": "P-PT-001",
                "Name": "Physical Therapy",
                "Category": "Rehabilitation",
                "Coverage": "PT, OT, Speech",
                "Prior Auth Required": "No",
                "Status": "Active",
                "Updated": "2024-09-10"
            }
        ]
        
        df = pd.DataFrame(policies)
        
        # Display as table
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Policy ID": st.column_config.TextColumn("Policy ID", width="small"),
                "Name": st.column_config.TextColumn("Policy Name", width="medium"),
                "Category": st.column_config.TextColumn("Category", width="small"),
                "Coverage": st.column_config.TextColumn("Coverage", width="large"),
                "Prior Auth Required": st.column_config.TextColumn("Prior Auth", width="small"),
                "Status": st.column_config.TextColumn("Status", width="small"),
                "Updated": st.column_config.TextColumn("Last Updated", width="small")
            }
        )
        
        st.divider()
        
        # Policy details
        st.subheader("Policy Details")
        
        selected_policy = st.selectbox(
            "Select a policy to view details",
            [p["Policy ID"] + " - " + p["Name"] for p in policies]
        )
        
        if selected_policy:
            policy_id = selected_policy.split(" - ")[0]
            policy = next((p for p in policies if p["Policy ID"] == policy_id), None)
            
            if policy:
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("Policy ID", policy["Policy ID"])
                    st.metric("Status", policy["Status"])
                
                with col2:
                    st.metric("Category", policy["Category"])
                    st.metric("Prior Auth Required", policy["Prior Auth Required"])
                
                with col3:
                    st.metric("Updated", policy["Updated"])
                    st.metric("Coverage Items", len(policy["Coverage"].split(", ")))
                
                st.divider()
                
                st.markdown("**Coverage Details**")
                for coverage in policy["Coverage"].split(", "):
                    st.write(f"✅ {coverage}")
                
                st.divider()
                
                st.markdown("**Criteria & Requirements**")
                
                criteria = {
                    "P-LS-001": [
                        "Chronic back pain lasting >6 weeks",
                        "Failed conservative treatment for 4+ weeks",
                        "Imaging compatible with clinical presentation"
                    ],
                    "P-CARD-001": [
                        "Symptoms suggestive of coronary disease",
                        "Age >40 years",
                        "Risk factors present"
                    ],
                    "P-MH-001": [
                        "Licensed mental health provider",
                        "Maximum 52 sessions per year"
                    ],
                    "P-PT-001": [
                        "MD referral required",
                        "Maximum 30 visits per year"
                    ]
                }
                
                for idx, criterion in enumerate(criteria.get(policy_id, []), 1):
                    st.write(f"{idx}. {criterion}")
                
                st.divider()
                
                # Edit policy (admin only)
                if st.checkbox("Edit This Policy"):
                    st.warning("⚠️ Admin access required")
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        new_status = st.selectbox("Status", ["Active", "Inactive", "Under Review"])
                        new_coverage = st.text_area("Coverage Items", value=policy["Coverage"])
                    
                    with col2:
                        new_auth_required = st.selectbox("Prior Auth Required", ["Yes", "No"])
                        new_notes = st.text_area("Notes")
                    
                    if st.button("Save Changes"):
                        st.success("✅ Policy updated (mock)")
    
    with tab2:
        st.subheader("Search Policies")
        
        search_term = st.text_input("Search by policy name or ID")
        search_category = st.multiselect(
            "Filter by category",
            ["Orthopedic", "Cardiology", "Behavioral Health", "Rehabilitation"]
        )
        prior_auth_filter = st.selectbox(
            "Prior Auth Required",
            ["All", "Yes", "No"]
        )
        
        if search_term or search_category or prior_auth_filter != "All":
            st.info("💡 Search would show filtered results here")
        else:
            st.info("📌 Enter search criteria to find policies")
    
    with tab3:
        st.subheader("Policy Analytics")
        
        # Mock analytics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Policies", 47)
        
        with col2:
            st.metric("Active Policies", 45)
        
        with col3:
            st.metric("Pending Review", 2)
        
        with col4:
            st.metric("Approval Rate", "86.5%")
        
        st.divider()
        
        st.markdown("**Most Used Policies**")
        
        usage_data = {
            "Policy": ["P-LS-001", "P-CARD-001", "P-PT-001", "P-MH-001"],
            "Uses (This Month)": [234, 156, 89, 67]
        }
        
        df_usage = pd.DataFrame(usage_data)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.bar_chart(df_usage.set_index("Policy"))
        
        with col2:
            st.dataframe(df_usage, use_container_width=True, hide_index=True)
        
        st.divider()
        
        st.markdown("**Approval Rate by Policy**")
        
        approval_data = {
            "Policy": ["P-LS-001", "P-CARD-001", "P-PT-001", "P-MH-001"],
            "Approval Rate (%)": [88, 82, 95, 92]
        }
        
        df_approval = pd.DataFrame(approval_data)
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.line_chart(df_approval.set_index("Policy"))
        
        with col2:
            st.dataframe(df_approval, use_container_width=True, hide_index=True)
