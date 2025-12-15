# Claims Review & Prior Authorization Agent

A production-grade AI-powered system for automated prior authorization review and claim decision making in healthcare. Leverages LangChain, LangGraph, and Azure OpenAI to process clinical documents and make evidence-based recommendations.

## 🎯 Features

- **Automated Prior Auth Review**: Process clinical documents and generate prior authorization decisions
- **Multi-Node Workflow**: Sophisticated 5-step processing pipeline with clinical evaluation
- **Dual Interface**: REST API and interactive Streamlit dashboard
- **Real-time Monitoring**: LangSmith integration for execution tracing and cost tracking
- **Medical Intelligence**: GPT-4 powered medical necessity evaluation
- **Production Ready**: Error handling, input validation, logging, and monitoring built-in

## 📋 System Overview

```
Clinical Document → API/UI → Document Extraction → Policy Matching 
  → Clinical Evaluation → Recommendation → Decision (APPROVED/PENDING/DENIED)
```

### Processing Pipeline

1. **Document Extraction** - Extract medical codes and clinical details from documents
2. **Policy Checking** - Match extracted codes against coverage policies
3. **Clinical Evaluation** - Assess medical necessity using clinical guidelines
4. **Recommendation Engine** - Synthesize findings into a decision
5. **Output Formatting** - Generate structured response with reasoning

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- Windows/Linux/Mac
- Azure OpenAI API access (GPT-4)
- LangSmith API key (optional, for tracing)

### Installation

```bash
# Clone repository
git clone <repository-url>
cd "Claims Review and Prior Auth Agent"

# Create conda environment
conda env create -f claims_review_agent/environment.yml
conda activate claims-review

# Install dependencies
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file in `claims_review_agent/`:

```env
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4

# LangSmith Configuration (Optional)
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_PROJECT=claims-review-agent
LANGSMITH_TRACING_V2=true

# Application Settings
LOG_LEVEL=INFO
ENVIRONMENT=production
```

## 📱 Running the Application

### Option 1: REST API Server

```bash
cd claims_review_agent
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

**API Endpoint**: `POST http://localhost:8000/v1/prior-auth`

**Example Request**:
```json
{
  "claim_id": "CLM-001",
  "patient_id": "PAT-12345",
  "clinical_document": "PRIOR AUTHORIZATION REQUEST: Patient is a 65-year-old with bilateral knee osteoarthritis (M17.0) requiring total knee arthroplasty (CPT 27447). Patient has failed conservative management including NSAIDs, PT, and injections over 2 years.",
  "policy_rules": ["ORTHO-001: Total knee arthroplasty covered when conservative treatment fails after 6+ months"]
}
```

**Example Response**:
```json
{
  "claim_id": "CLM-001",
  "decision": "APPROVED",
  "confidence_score": 0.95,
  "reasoning": "Patient meets all criteria: diagnosis of osteoarthritis confirmed, failed conservative management documented, procedure code 27447 is covered under policy ORTHO-001.",
  "processing_metrics": {
    "total_duration_ms": 15342,
    "llm_calls": 2,
    "tokens_used": 2097
  }
}
```

### Option 2: Streamlit Dashboard

```bash
cd claims_review_agent
streamlit run ui/app.py
```

**Dashboard Features**:
- Upload clinical documents
- Interactive claim review
- Real-time decision display
- Processing metrics and confidence scores

Access dashboard at: `http://localhost:8501`

## 🏗️ Project Structure

```
claims_review_agent/
├── api/                      # FastAPI application
│   └── main.py              # REST API endpoints
├── ui/                       # Streamlit dashboard
│   └── app.py               # Interactive web interface
├── agents/                   # LangChain agents
│   ├── document_extractor.py
│   ├── policy_checker.py
│   ├── clinical_evaluator.py
│   ├── recommender.py
│   └── output_formatter.py
├── graph/                    # LangGraph workflow
│   └── workflow.py          # 5-node processing pipeline
├── models/                   # Pydantic models
│   ├── domain_models.py      # Core domain models
│   ├── request_models.py     # API request models
│   └── response_models.py    # API response models
├── security/                 # Security & validation
│   ├── input_guard.py        # Input validation
│   ├── input_validator.py
│   ├── prompt_injection.py
│   └── scope_validator.py
├── config/                   # Configuration
│   ├── settings.py           # App settings
│   └── logging_config.py     # Logging setup
├── core/                     # Core functionality
│   ├── state.py              # State management
│   ├── constants.py          # Constants
│   └── exceptions.py         # Custom exceptions
├── data/                     # Sample data
│   ├── sample_claims/        # Example claims
│   ├── clinical_guidelines/  # Reference guidelines
│   └── policy_rules/         # Sample policies
├── tests/                    # Test suite
│   ├── test_models.py
│   ├── test_agents/
│   ├── test_integration/
│   └── test_security/
├── environment.yml           # Conda environment
└── verify_setup.py          # Setup verification script
```

## 🏛️ Technical Architecture

### MCP (Model Context Protocol) Integration

The system leverages **3 MCP servers** for specialized data extraction and policy matching:

#### 1. **Policy Database Server** (`policy_db`)
- **Purpose**: Query and match CPT/ICD codes against coverage policies
- **Tools Available**:
  - `query_by_cpt()` - Look up policies by CPT procedure codes
  - `query_by_icd()` - Look up policies by ICD diagnosis codes
- **Communication**: Stdio pipes with JSON-RPC protocol
- **Fallback**: Direct LLM agent when MCP unavailable

#### 2. **Document Parser Server** (`document_parser`)
- **Purpose**: Extract structured data from clinical documents
- **Tools Available**:
  - `extract_text()` - Extract and clean text from documents
  - `parse_claim()` - Parse claim metadata (line counts, structure)
- **Communication**: Stdio pipes with JSON-RPC protocol
- **Fallback**: Direct LLM agent for medical code extraction

#### 3. **Clinical Guidelines Server** (`clinical_guidelines`)
- **Purpose**: Evaluate medical necessity against clinical evidence
- **Tools Available**:
  - `evaluate_medical_necessity()` - Check evidence-based guidelines
- **Communication**: Stdio pipes with JSON-RPC protocol
- **Fallback**: Direct LLM agent when guidelines server unavailable

### Workflow with MCP Integration

```
Input Document
    ↓
┌─ DocumentExtractorWrapper
│   ├─ Try: MCP extract_text() [metadata only]
│   └─ Fallback: LLM-based code extraction ✓ (preferred)
    ↓
┌─ PolicyCheckerWrapper
│   ├─ Try: MCP policy_db queries (if codes available)
│   └─ Fallback: LLM-based policy matching ✓ (preferred)
    ↓
┌─ ClinicalEvaluatorWrapper
│   ├─ Try: MCP clinical_guidelines evaluation
│   └─ Fallback: LLM-based medical necessity assessment ✓ (preferred)
    ↓
┌─ RecommenderAgent (Direct LLM - no MCP)
│   └─ Synthesize findings → Decision
    ↓
┌─ OutputFormatterAgent (Direct LLM)
│   └─ Format final response
    ↓
APPROVED/PENDING/DENIED Decision
```

### MCP vs LLM Fallback Strategy

| Component | MCP Available | MCP Used | Reason |
|-----------|---------------|----------|--------|
| Document Extractor | ✅ Yes | ❌ No | MCP only provides metadata; LLM better for medical code extraction |
| Policy Checker | ✅ Yes | ❌ Sometimes | LLM more flexible for policy matching; MCP used when direct code lookup needed |
| Clinical Evaluator | ✅ Yes | ❌ Sometimes | LLM provides better clinical reasoning; MCP used for guideline lookups |
| Recommender | ❌ No | N/A | Requires complex reasoning; LLM only |
| Output Formatter | ❌ No | N/A | Pure formatting; LLM only |

### Message Protocol

**MCP Client ↔ Server Communication**:
```
Client → Server (JSON-RPC 2.0):
{
  "jsonrpc": "2.0",
  "id": 1765783459952,
  "method": "tools/call",
  "params": {
    "name": "query_by_cpt",
    "arguments": {"code": "27447"}
  }
}
<NEWLINE>

Server → Client (JSON-RPC 2.0):
{
  "jsonrpc": "2.0",
  "id": 1765783459952,
  "result": {
    "success": true,
    "policies": ["ORTHO-001: Total knee arthroplasty..."]
  }
}
<NEWLINE>
```

**Protocol Details**:
- Format: Newline-delimited JSON-RPC 2.0
- Transport: Stdio pipes (subprocess)
- Initialization: Requires explicit `initialize()` handshake before tool calls
- Request Matching: Request IDs used to match responses across multiple messages
- Concurrency: Per-server asyncio locks prevent concurrent requests (stdio not multiplexed)

### Hybrid Architecture Benefits

1. **Reliability**: LLM fallback ensures processing continues if MCP unavailable
2. **Performance**: Direct LLM for reasoning tasks; MCP for data lookup when beneficial
3. **Flexibility**: Easy to enable/disable MCP servers without code changes
4. **Monitoring**: All decisions tracked in LangSmith regardless of MCP/LLM path

## 🔌 API Documentation

### POST /v1/prior-auth

Process a claim and generate a prior authorization decision.

**Request Body**:
```python
{
    "claim_id": str,                    # Unique claim identifier
    "patient_id": str,                  # Patient identifier
    "clinical_document": str,           # Clinical document text
    "policy_rules": List[str],          # Applicable policies
    "additional_context": dict          # Optional metadata
}
```

**Response**:
```python
{
    "claim_id": str,                    # Original claim ID
    "decision": str,                    # APPROVED / PENDING / DENIED
    "confidence_score": float,          # 0-1 confidence
    "reasoning": str,                   # Decision justification
    "processing_metrics": {
        "total_duration_ms": int,
        "llm_calls": int,
        "tokens_used": int
    }
}
```

**Status Codes**:
- `200 OK` - Decision generated successfully
- `400 Bad Request` - Invalid input
- `422 Unprocessable Entity` - Validation error
- `500 Internal Server Error` - Processing error

## 📊 Monitoring & Tracing

### LangSmith Dashboard

When enabled, all claims are traced in real-time at [smith.langchain.com](https://smith.langchain.com):

```env
LANGSMITH_TRACING_V2=true
LANGSMITH_API_KEY=your_key
LANGSMITH_PROJECT=claims-review-agent
```

### Local Logging

Logs are stored in `output/logs/`:

```bash
# View latest logs
Get-Content output/logs/claims_review.log -Tail 50
```

## 🧪 Testing

### Run Full Test Suite

```bash
cd claims_review_agent
python -m pytest tests/ -v
```

### Run Specific Tests

```bash
# Test models
pytest tests/test_models.py -v

# Test security
pytest tests/test_security/ -v

# Test integration
pytest tests/test_integration/ -v
```

### Verify Setup

```bash
python verify_setup.py
```

## 📈 Performance

Typical performance metrics for a claim:

- **Total Processing Time**: 12-18 seconds
- **LLM API Calls**: 2-3 calls
- **Tokens Used**: 1,500-2,500 tokens
- **Cost per Claim**: ~$0.02-0.04 (at current Azure OpenAI rates)

## 🔒 Security Features

- **Input Validation**: Comprehensive validation of all inputs
- **Prompt Injection Prevention**: Guards against prompt injection attacks
- **Scope Validation**: Ensures requests stay within authorized scope
- **Rate Limiting**: Request throttling (configured in API)
- **Logging**: Detailed audit logs of all decisions

## 🐛 Troubleshooting

### API Server Won't Start

```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000

# Kill process using port
taskkill /PID <PID> /F

# Restart with different port
uvicorn api.main:app --port 8001
```

### Azure OpenAI Connection Issues

```bash
# Verify credentials
python -c "import os; print(os.getenv('AZURE_OPENAI_API_KEY'))"

# Test connection
python verify_setup.py
```

### High Memory Usage

- Reduce batch processing size
- Clear output/logs directory
- Restart application

### LangSmith Not Capturing Traces

1. Verify API key is set: `echo $env:LANGSMITH_API_KEY`
2. Check `LANGSMITH_TRACING_V2=true`
3. Confirm network connectivity to smith.langchain.com

## 📚 Documentation

For detailed information on:
- **Architecture & Design**: See source code comments
- **API Examples**: Check `data/sample_claims/`
- **Agent Implementations**: See `agents/` directory
- **Configuration Options**: See `config/settings.py`

## 🤝 Contributing

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes with tests
3. Run test suite: `pytest tests/`
4. Submit pull request with clear description

## 📜 License

This project is proprietary and confidential. All rights reserved.

## 💼 Support

For issues or questions:
1. Check troubleshooting section above
2. Review logs in `output/logs/`
3. Contact development team

## 🔄 Version History

### v1.0.0 (Current)
- ✅ Complete 5-node workflow
- ✅ REST API with FastAPI
- ✅ Streamlit interactive dashboard
- ✅ LangSmith integration
- ✅ Production-grade error handling
- ✅ Comprehensive logging
- ✅ Security validations

---

**Last Updated**: December 15, 2025  
**Status**: Production Ready ✅
