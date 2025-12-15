# Streamlit UI for Claims Review Agent

Complete web-based user interface for the Claims Review Agent using Streamlit.

## 📁 Directory Structure

```
ui/
├── app.py                      # Main Streamlit app entry point
├── utils.py                    # Utility functions and API client
├── components/
│   ├── __init__.py
│   └── components.py          # Reusable Streamlit components
├── pages/
│   ├── __init__.py
│   ├── dashboard.py           # Dashboard page (Page 1)
│   ├── new_request.py         # New request form (Page 2)
│   ├── review_history.py      # Historical requests (Page 3)
│   ├── policy_rules.py        # Policy management
│   └── settings.py            # Application settings
└── README.md                  # This file

.streamlit/
├── config.toml               # Streamlit configuration
```

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- FastAPI server running on http://localhost:8000
- Streamlit and dependencies installed

### Installation

```bash
# Install dependencies (already installed)
pip install streamlit plotly requests

# OR from requirements
pip install -r requirements.txt
```

### Running the UI

#### Option 1: From Project Root
```bash
cd claims_review_agent
streamlit run ui/app.py
```

#### Option 2: Using Python directly
```bash
cd claims_review_agent
python -m streamlit run ui/app.py
```

The UI will open in your browser at `http://localhost:8501`

## 📄 Pages Overview

### 1. **Dashboard** (`dashboard.py`) - Page 1
Home page with key metrics and current request workflow visualization.

**Features:**
- Real-time metrics (pending, approved, denied counts)
- Processing time averages
- Current request workflow with agent timeline
- Document extraction results
- Patient information display
- Procedure details
- Policy match results

**Data Sources:**
- Mock metrics (from `MockDashboardMetrics`)
- Current response from `st.session_state.last_response`

### 2. **New Request** (`new_request.py`) - Page 2
Form for submitting new prior authorization requests.

**Features:**
- Multi-step form with validation
- Patient information fields
- Clinical documentation upload/paste
- Procedure and code entry
- Request summary sidebar
- Real-time form validation
- API submission with error handling

**Form Sections:**
1. Patient Information (name, DOB, member ID, insurance)
2. Clinical Documentation (file upload or paste)
3. Procedure Information (name, CPT, ICD-10 codes)
4. Request Summary (auto-generated)

**Output:**
- Submits to POST /v1/prior-auth
- Displays decision immediately
- Stores in request history
- Shows next steps based on decision

### 3. **Review History** (`review_history.py`) - Page 3
View and analyze past requests.

**Features:**
- Search and filter requests
- Historical data table
- Detailed request view with full analysis
- Decision details with confidence gauge
- Policy evaluation breakdown
- Clinical assessment display
- Agent processing timeline
- Export options (JSON, PDF, Print)
- Appeal functionality for denied requests

**Functionality:**
- Search by patient name or claim ID
- Filter by decision status
- Date range filtering
- View full decision reasoning
- Display confidence scores with gauges
- Show processing metrics
- Appeal workflow for denied requests

### 4. **Policy Rules** (`policy_rules.py`)
Browse and manage authorization policies.

**Features:**
- Browse available policies
- View policy details and criteria
- Search and filter policies
- Analytics dashboard
- Policy usage trends
- Approval rates by policy
- Policy editing (admin)

### 5. **Settings** (`settings.py`)
Application configuration and preferences.

**Features:**
- User preferences (theme, language, timezone)
- Notification settings
- System settings (API, processing, security)
- API health check
- Advanced configuration
- About and documentation links

## 🔧 Components (`components/components.py`)

Reusable Streamlit components for consistent UI:

### Display Components
- `render_metric_card()` - Display a metric in a card
- `render_decision_badge()` - Show decision with emoji and color
- `render_confidence_gauge()` - Circular confidence score visualization
- `render_agent_timeline()` - Display processing pipeline stages
- `render_policy_evaluation()` - Policy check results display
- `render_clinical_assessment()` - Clinical evaluation details
- `render_patient_summary()` - Patient information card
- `render_extracted_information()` - Document extraction summary
- `render_procedure_info()` - Procedure and code details

### Form Components
- `render_form_field()` - Generic form field renderer
- `render_loading_spinner()` - Loading indicator with message
- `render_success_message()` - Success notification
- `render_error_message()` - Error notification
- `render_warning_message()` - Warning notification
- `render_info_message()` - Info notification

### Utility Functions
- `get_decision_color()` - Map decision to color
- `get_decision_emoji()` - Map decision to emoji
- `get_agent_status_emoji()` - Map agent status to emoji
- `format_duration()` - Format milliseconds to readable string
- `format_confidence()` - Format confidence score with level

## 🔌 Utilities (`utils.py`)

### APIClient Class
```python
client = APIClient()
response = client.submit_prior_auth(request_data)
health = client.get_health()
```

Methods:
- `submit_prior_auth(request_data)` - Submit request to API
- `get_health()` - Check API health status

### MockDashboardMetrics Class
Provides mock data for MVP until backend endpoint is added.

```python
metrics = MockDashboardMetrics.get_metrics()
# Returns: pending_reviews, approved_today, denied_today, etc.
```

### Helper Functions
- `format_duration(milliseconds)` - Convert ms to readable format
- `format_confidence(score)` - Format confidence with description
- `get_decision_color(decision)` - Get hex color for decision
- `get_decision_emoji(decision)` - Get emoji for decision
- `get_agent_status_emoji(status)` - Get emoji for status
- `parse_agent_trace(trace)` - Format trace for display
- `create_request_summary_dict(...)` - Create request summary

## 🎨 Styling

### Theme Colors
- Primary: `#0066cc` (Blue)
- Success: `#10B981` (Green)
- Error: `#EF4444` (Red)
- Warning: `#F59E0B` (Amber)
- Background: `#ffffff` (White)
- Secondary Background: `#f8f9fa` (Light Gray)

### Custom CSS
Custom CSS included in `app.py`:
- Sidebar styling
- Heading styles
- Card layouts
- Metric displays

## 📡 API Integration

The UI communicates with the FastAPI backend:

### Endpoints Used
- `POST /v1/prior-auth` - Submit prior authorization request
- `GET /health` - Check API health status
- `GET /v1/mcp/tools` - List available tools (future)
- `POST /v1/mcp/invoke` - Invoke tools (future)
- `GET /v1/config` - Get configuration (future)

### Request Format
```json
{
  "patient": {
    "member_id": "A123456789",
    "first_name": "John",
    "last_name": "Doe",
    "date_of_birth": "1985-05-20"
  },
  "diagnoses": [
    {"code": "M54.5", "is_primary": true}
  ],
  "procedures": [
    {"code": "72148"}
  ],
  "service": {
    "service_type": "MRI of Lumbar Spine",
    "service_date_from": "2024-08-01",
    "service_date_to": "2024-08-01"
  },
  "clinical_document": "...",
  "payer_id": "HealthWell Inc.",
  "urgency": "routine"
}
```

### Response Format
```json
{
  "decision": "APPROVED",
  "confidence_score": 0.96,
  "reasoning": "...",
  "conditions": [...],
  "required_documentation": [],
  "agent_trace": [...],
  "processing_metrics": {...}
}
```

## 🔄 Session State Management

Streamlit session state stores:

```python
st.session_state.request_history       # List of all submitted requests
st.session_state.current_request       # Currently viewed request
st.session_state.last_response         # Last API response
st.session_state.selected_request_idx  # Index of selected request
```

## 🧪 Testing the UI

### Manual Testing Steps

1. **Start API Server**
   ```bash
   cd claims_review_agent
   python api/main.py
   ```

2. **Start Streamlit**
   ```bash
   cd claims_review_agent
   streamlit run ui/app.py
   ```

3. **Test New Request Page**
   - Fill in form with sample data
   - Click "Submit Request"
   - Verify decision is displayed

4. **Test Dashboard**
   - After submitting request
   - Dashboard should show updated metrics
   - Timeline should display agent execution

5. **Test Review History**
   - Previous requests should appear
   - Click "View Details" to see full response

## ⚠️ Known Limitations (MVP)

1. **Dashboard Metrics** - Using mock data (MockDashboardMetrics)
   - Need backend endpoint: `GET /v1/dashboard/metrics`
   - Currently returns hardcoded values

2. **File Upload** - Text extraction not implemented
   - File upload works but content stored as filename only
   - Need: PDF/DOCX text extraction utility

3. **Request History** - In-memory only
   - Stored in Streamlit session state
   - Lost on app restart
   - Need: Database integration

4. **Real-time Status** - Not implemented
   - Shows final status only
   - Processing takes 5-10 seconds
   - Need: WebSocket or polling endpoint

5. **Export to PDF** - Not implemented
   - Button present but non-functional
   - Need: PDF generation library

## 🔮 Future Enhancements

### Phase B.2 (Backend Enhancements)
- Add dashboard metrics endpoint
- Implement file text extraction
- Add request history persistence
- Real-time status updates

### Phase B.3 (UI Enhancements)
- PDF export functionality
- Batch request processing
- Advanced analytics dashboard
- User authentication/authorization
- Multi-language support
- Dark mode support

### Phase B.4 (Integration)
- Database backend for history
- Email notifications
- Webhook integrations
- API key management
- Audit logging

## 📊 Performance

- **Load Time**: ~2-3 seconds on first load
- **Form Submission**: ~5-10 seconds (API processing time)
- **Page Navigation**: Instant
- **Responsive**: Works on desktop, tablets, mobile

## 🔒 Security

Current implementation:
- API calls use HTTP (development only)
- No authentication on UI (development only)
- Input validation on form fields
- API input guard validates all requests

For production:
- Switch to HTTPS
- Add user authentication
- Implement authorization roles
- Add CSRF protection
- Enable CORS properly
- Sanitize all user inputs

## 📞 Support

For issues or questions:
1. Check that API server is running on http://localhost:8000
2. Check browser console for errors (F12)
3. Check Streamlit server logs
4. Verify all imports are available

## 📝 License

MIT License - See LICENSE file

## 👥 Authors

Claims Review Agent Team - December 2024

---

**Status**: MVP Ready ✅  
**Last Updated**: December 4, 2024  
**Version**: 1.0.0
