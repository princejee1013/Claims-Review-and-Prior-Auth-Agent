"""Utility functions for Streamlit UI."""
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
import requests

# API configuration
API_BASE_URL = "http://localhost:8000"
API_TIMEOUT = 300  # 5 minutes - LLM calls can be slow, especially with concurrent requests


class APIClient:
    """Client for interacting with Claims Review API."""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url.rstrip("/")
    
    def submit_prior_auth(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Submit prior authorization request.
        
        Args:
            request_data: Prior auth request payload
            
        Returns:
            Response from API
            
        Raises:
            Exception: If API call fails
        """
        try:
            response = requests.post(
                f"{self.base_url}/v1/prior-auth",
                json=request_data,
                timeout=API_TIMEOUT
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            raise Exception("Cannot connect to API. Make sure the API is running on http://localhost:8000")
        except requests.exceptions.HTTPError as e:
            error_detail = e.response.json().get("detail", str(e))
            raise Exception(f"API Error: {error_detail}")
        except Exception as e:
            raise Exception(f"Error submitting request: {str(e)}")
    
    def get_health(self) -> Dict[str, Any]:
        """Get API health status.
        
        Returns:
            Health check response
        """
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=API_TIMEOUT
            )
            response.raise_for_status()
            return response.json()
        except Exception:
            return {"status": "unhealthy", "error": "Cannot reach API"}


class MockDashboardMetrics:
    """Mock dashboard metrics for MVP (until backend endpoint added)."""
    
    @staticmethod
    def get_metrics() -> Dict[str, Any]:
        """Get mock dashboard metrics."""
        return {
            "pending_reviews": 14,
            "approved_today": 32,
            "denied_today": 5,
            "avg_processing_time_seconds": 135,  # 2m 15s
            "total_requests_processed": 847,
            "approval_rate": 0.865,  # 86.5%
            "timestamp": datetime.now().isoformat()
        }


def format_duration(milliseconds: Optional[float]) -> str:
    """Format duration in milliseconds to readable string.
    
    Args:
        milliseconds: Duration in milliseconds
        
    Returns:
        Formatted duration string
    """
    if not milliseconds:
        return "N/A"
    
    seconds = milliseconds / 1000
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = seconds / 60
    if minutes < 60:
        return f"{minutes:.1f}m"
    hours = minutes / 60
    return f"{hours:.1f}h"


def format_confidence(score: float) -> str:
    """Format confidence score with description.
    
    Args:
        score: Confidence score (0.0 - 1.0)
        
    Returns:
        Formatted string with score and description
    """
    percentage = score * 100
    if percentage >= 90:
        level = "Very High"
    elif percentage >= 75:
        level = "High"
    elif percentage >= 60:
        level = "Medium"
    else:
        level = "Low"
    return f"{percentage:.0f}% ({level})"


def get_decision_color(decision: str) -> str:
    """Get color for decision status.
    
    Args:
        decision: Decision status (APPROVED, DENIED, PENDING_INFO, etc)
        
    Returns:
        Color code for display
    """
    decision_upper = decision.upper()
    if decision_upper == "APPROVED":
        return "#10B981"  # green
    elif decision_upper == "DENIED":
        return "#EF4444"  # red
    elif decision_upper == "PENDING_INFO":
        return "#F59E0B"  # amber
    else:
        return "#6B7280"  # gray


def get_decision_emoji(decision: str) -> str:
    """Get emoji for decision status.
    
    Args:
        decision: Decision status
        
    Returns:
        Emoji character
    """
    decision_upper = decision.upper()
    if decision_upper == "APPROVED":
        return "✅"
    elif decision_upper == "DENIED":
        return "❌"
    elif decision_upper == "PENDING_INFO":
        return "⏳"
    else:
        return "❓"


def get_agent_status_emoji(status: str) -> str:
    """Get emoji for agent processing status.
    
    Args:
        status: Agent status (completed, processing, failed, pending)
        
    Returns:
        Emoji character
    """
    status_lower = status.lower()
    if status_lower == "completed":
        return "✅"
    elif status_lower == "processing":
        return "⏳"
    elif status_lower == "failed":
        return "❌"
    else:
        return "⚪"


def parse_agent_trace(trace: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Parse agent trace for display.
    
    Args:
        trace: Raw trace list from API response
        
    Returns:
        Formatted trace for display
    """
    formatted_trace = []
    for entry in trace:
        formatted_entry = {
            "agent": entry.get("agent_name", "Unknown"),
            "status": entry.get("status", "unknown"),
            "duration": format_duration(entry.get("duration_ms")),
            "tokens": entry.get("tokens_used", 0),
            "error": entry.get("error"),
            "emoji": get_agent_status_emoji(entry.get("status", "pending"))
        }
        formatted_trace.append(formatted_entry)
    return formatted_trace


def create_request_summary_dict(
    patient_name: str,
    member_id: str,
    procedures: List[str],
    cpt_codes: List[str],
    icd10_codes: List[str],
    service_date: Optional[str] = None
) -> Dict[str, Any]:
    """Create request summary dictionary.
    
    Args:
        patient_name: Patient name
        member_id: Member ID
        procedures: List of procedure descriptions
        cpt_codes: List of CPT codes
        icd10_codes: List of ICD-10 codes
        service_date: Service date
        
    Returns:
        Request summary dictionary
    """
    return {
        "patient_name": patient_name,
        "member_id": member_id,
        "procedures": procedures,
        "cpt_codes": cpt_codes,
        "icd10_codes": icd10_codes,
        "service_date": service_date or datetime.now().strftime("%Y-%m-%d")
    }
