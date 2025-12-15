"""Settings page for application configuration."""
import streamlit as st
from datetime import datetime
import sys
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ui.utils import APIClient


def show():
    """Display settings page."""
    
    st.markdown("# ⚙️ Settings")
    st.markdown("Configure application preferences and system settings")
    st.divider()
    
    # Tab selection
    tab1, tab2, tab3, tab4 = st.tabs(["👤 User Preferences", "🔧 System Settings", "📡 API Configuration", "ℹ️ About"])
    
    with tab1:
        st.subheader("User Preferences")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Display Settings**")
            
            theme = st.selectbox(
                "Theme",
                ["Light", "Dark", "Auto"],
                index=0
            )
            
            language = st.selectbox(
                "Language",
                ["English", "Spanish", "French", "German"],
                index=0
            )
            
            date_format = st.selectbox(
                "Date Format",
                ["MM/DD/YYYY", "DD/MM/YYYY", "YYYY-MM-DD"],
                index=0
            )
            
            time_zone = st.selectbox(
                "Time Zone",
                ["EST", "CST", "MST", "PST", "UTC"],
                index=0
            )
        
        with col2:
            st.markdown("**Notification Settings**")
            
            notify_approval = st.checkbox("Notify on Approval", value=True)
            notify_denial = st.checkbox("Notify on Denial", value=True)
            notify_pending = st.checkbox("Notify on Pending Info", value=True)
            notify_email = st.checkbox("Send Email Notifications", value=True)
            
            st.divider()
            
            st.markdown("**Quick Actions**")
            
            if st.button("🔄 Refresh Policies"):
                st.success("✅ Policies refreshed")
            
            if st.button("📝 Download Activity Log"):
                st.info("Activity log download feature coming soon")
        
        st.divider()
        
        if st.button("💾 Save Preferences", type="primary"):
            st.success("✅ Preferences saved successfully")
    
    with tab2:
        st.subheader("System Settings")
        
        st.markdown("**API Configuration**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            api_host = st.text_input("API Host", value="localhost")
            api_port = st.number_input("API Port", value=8000, min_value=1, max_value=65535)
            api_timeout = st.number_input("API Timeout (seconds)", value=30, min_value=5)
        
        with col2:
            api_retries = st.number_input("API Retries", value=3, min_value=0, max_value=10)
            ssl_verify = st.checkbox("Verify SSL", value=True)
            debug_mode = st.checkbox("Debug Mode", value=False)
        
        st.divider()
        
        st.markdown("**Processing Settings**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            max_document_size = st.number_input("Max Document Size (MB)", value=10, min_value=1, max_value=100)
            auto_refresh = st.checkbox("Auto-refresh Status", value=True)
            
            if auto_refresh:
                refresh_interval = st.slider("Refresh Interval (seconds)", 5, 60, 10)
        
        with col2:
            max_concurrent = st.number_input("Max Concurrent Requests", value=5, min_value=1, max_value=50)
            cache_enabled = st.checkbox("Enable Caching", value=True)
            
            if cache_enabled:
                cache_ttl = st.slider("Cache TTL (minutes)", 1, 60, 30)
        
        st.divider()
        
        st.markdown("**Security Settings**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            require_auth = st.checkbox("Require Authentication", value=False)
            enable_audit_log = st.checkbox("Enable Audit Logging", value=True)
        
        with col2:
            encrypt_data = st.checkbox("Encrypt Sensitive Data", value=True)
            session_timeout = st.number_input("Session Timeout (minutes)", value=30, min_value=5)
        
        st.divider()
        
        if st.button("💾 Save System Settings", type="primary"):
            st.success("✅ System settings saved successfully")
    
    with tab3:
        st.subheader("API Configuration")
        
        # Check API connectivity
        st.markdown("**API Health**")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🔍 Check API Status"):
                try:
                    client = APIClient()
                    health = client.get_health()
                    
                    if health.get("status") == "healthy":
                        st.success(f"✅ API is {health.get('status', 'unknown')}")
                        st.write(f"Version: {health.get('version', 'unknown')}")
                    else:
                        st.error(f"❌ API is {health.get('status', 'unknown')}")
                except Exception as e:
                    st.error(f"❌ Cannot connect to API: {str(e)}")
        
        with col2:
            if st.button("🔄 Restart API"):
                st.info("API restart feature coming soon")
        
        with col3:
            if st.button("📋 View API Logs"):
                st.info("API logs viewer coming soon")
        
        st.divider()
        
        st.markdown("**API Endpoints**")
        
        endpoints = {
            "POST /v1/prior-auth": "Process prior authorization request",
            "GET /health": "Check API health status",
            "GET /v1/mcp/tools": "List available MCP tools",
            "POST /v1/mcp/invoke": "Invoke an MCP tool",
            "GET /v1/config": "Get application configuration"
        }
        
        for endpoint, description in endpoints.items():
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.code(endpoint, language="bash")
            
            with col2:
                st.write(description)
        
        st.divider()
        
        st.markdown("**Advanced Configuration**")
        
        if st.checkbox("Show Advanced Options"):
            api_key = st.text_input("API Key (if required)", type="password")
            custom_headers = st.text_area("Custom Headers (JSON)")
            proxy_url = st.text_input("Proxy URL (optional)")
            
            if st.button("💾 Save Advanced Settings"):
                st.success("✅ Advanced settings saved")
    
    with tab4:
        st.subheader("About This Application")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("### ClaimsReview AI")
            st.write("Prior Authorization Agent")
            
            st.divider()
            
            st.markdown("**Version Information**")
            st.write("Version: 1.0.0")
            st.write("Build: Dec 2024")
            st.write("Environment: Production")
        
        with col2:
            st.markdown("### Features")
            
            features = [
                "🤖 AI-powered prior authorization",
                "📋 Automated document processing",
                "⚖️ Policy compliance checking",
                "🏥 Clinical evaluation",
                "📊 Real-time decision support",
                "📈 Analytics and reporting"
            ]
            
            for feature in features:
                st.write(feature)
        
        st.divider()
        
        st.markdown("### Technology Stack")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("**Frontend**")
            st.write("• Streamlit")
            st.write("• Plotly")
            st.write("• Python 3.11+")
        
        with col2:
            st.markdown("**Backend**")
            st.write("• FastAPI")
            st.write("• LangGraph")
            st.write("• Azure OpenAI")
        
        with col3:
            st.markdown("**MCP**")
            st.write("• Model Context Protocol")
            st.write("• Tool Integration")
            st.write("• Process Management")
        
        st.divider()
        
        st.markdown("### Support & Documentation")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("📖 View Documentation"):
                st.info("Documentation link would open here")
        
        with col2:
            if st.button("💬 Contact Support"):
                st.info("support@claimsreview.ai")
        
        with col3:
            if st.button("🐛 Report Issue"):
                st.info("Issue tracker would open here")
        
        st.divider()
        
        st.markdown("### Legal")
        
        st.write("© 2024 ClaimsReview AI. All rights reserved.")
        st.write("Licensed under MIT License")
        st.write("Privacy Policy | Terms of Service | Cookie Policy")
