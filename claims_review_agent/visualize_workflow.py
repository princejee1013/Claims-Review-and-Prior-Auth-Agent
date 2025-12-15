#!/usr/bin/env python
"""Generate workflow visualization as PNG, HTML, or ASCII."""

import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from graph.workflow import create_claim_processing_graph


def visualize_as_ascii():
    """Print ASCII diagram of the workflow."""
    print("\n" + "="*80)
    print("CLAIMS REVIEW AGENT - WORKFLOW DIAGRAM (ASCII)")
    print("="*80 + "\n")
    
    ascii_diagram = """
    ┌─────────────────────────────────────────────────────────────┐
    │                      START                                   │
    │                        │                                     │
    │                        ▼                                     │
    │          ┌──────────────────────────┐                        │
    │          │  1. DOCUMENT EXTRACTOR   │                        │
    │          │  (Extract from clinical │                        │
    │          │   documents)            │                        │
    │          └──────────┬───────────────┘                        │
    │                     │                                        │
    │         ┌───────────┴──────────┐                             │
    │         │ Failed?              │ Success                     │
    │         ▼                      ▼                             │
    │   [ERROR HANDLER]  ┌──────────────────────────┐              │
    │         │          │  2. POLICY CHECKER       │              │
    │         │          │  (Find matching         │              │
    │         │          │   policies)             │              │
    │         │          └──────────┬───────────────┘              │
    │         │                     │                             │
    │         │         ┌───────────┴──────────┐                  │
    │         │         │ Failed?              │ Success          │
    │         │         ▼                      ▼                  │
    │         │   [ERROR HANDLER]  ┌──────────────────────────┐   │
    │         │         │          │ 3. CLINICAL EVALUATOR    │   │
    │         │         │          │ (Medical necessity      │   │
    │         │         │          │  assessment)           │   │
    │         │         │          └──────────┬───────────────┘   │
    │         │         │                     │                  │
    │         │         │         ┌───────────┴──────────┐        │
    │         │         │         │ Failed?              │Success │
    │         │         │         ▼                      ▼        │
    │         │         │   [ERROR HANDLER]  ┌──────────────────┐ │
    │         │         │         │          │ 4. RECOMMENDER   │ │
    │         │         │         │          │ (APPROVED/DENIED)│ │
    │         │         │         │          └──────────┬────────┘ │
    │         │         │         │                     │          │
    │         │         │         │         ┌───────────┴──────────┤
    │         │         │         │         │ Failed?              │
    │         │         │         │         ▼                      │
    │         │         │         │   [ERROR HANDLER]              │
    │         │         │         │         │                      │
    │         └─────────┴─────────┴─────────┼──────┐               │
    │                                       │      ▼               │
    │                               ┌──────────────────────────┐   │
    │                               │  5. OUTPUT FORMATTER     │   │
    │                               │  (Format response)       │   │
    │                               └──────────┬───────────────┘   │
    │                                          │                   │
    │                                          ▼                   │
    │                                        END ✅                │
    └─────────────────────────────────────────────────────────────┘

    AGENTS:
    1️⃣  DOCUMENT EXTRACTOR
        Input:  raw_clinical_document
        Output: extraction {patient_name, diagnoses, procedures, ...}
    
    2️⃣  POLICY CHECKER
        Input:  extraction
        Output: policy_matches {policy_id, policy_name, coverage_percentage, ...}
    
    3️⃣  CLINICAL EVALUATOR
        Input:  extraction, policy_matches
        Output: clinical_evaluation {is_medically_necessary, confidence_score, ...}
    
    4️⃣  RECOMMENDER
        Input:  extraction, policy_matches, clinical_evaluation
        Output: recommendation {decision: APPROVED/DENIED/PENDING_INFO, ...}
    
    5️⃣  OUTPUT FORMATTER
        Input:  All accumulated state
        Output: Final response with all details
    
    ❌ ERROR HANDLER (at each stage)
        Input:  State with error
        Output: Failed status, error message
    """
    
    print(ascii_diagram)
    print("="*80)
    print("Total Agents: 4 | Total Nodes: 6 (including error handler & output formatter)")
    print("="*80 + "\n")


def visualize_as_mermaid():
    """Generate Mermaid diagram (can be rendered on GitHub, etc.)."""
    print("\n" + "="*80)
    print("MERMAID DIAGRAM (paste into https://mermaid.live)")
    print("="*80 + "\n")
    
    mermaid_diagram = """```mermaid
graph TD
    START([START])
    DE["1. DOCUMENT EXTRACTOR<br/>(Extract Clinical Data)"]
    PC["2. POLICY CHECKER<br/>(Find Matching Policies)"]
    CE["3. CLINICAL EVALUATOR<br/>(Medical Necessity)"]
    REC["4. RECOMMENDER<br/>(Decision)"]
    OF["5. OUTPUT FORMATTER<br/>(Format Response)"]
    EH["ERROR HANDLER<br/>(Log Error & Fail)"]
    END_OK([END SUCCESS])
    END_FAIL([END FAILED])
    
    START --> DE
    
    DE -->|Success| PC
    DE -->|Failed| EH
    
    PC -->|Success| CE
    PC -->|Failed| EH
    
    CE -->|Success| REC
    CE -->|Failed| EH
    
    REC -->|Success| OF
    REC -->|Failed| EH
    
    OF --> END_OK
    EH --> END_FAIL
    
    style DE fill:#e1f5ff
    style PC fill:#f3e5f5
    style CE fill:#e8f5e9
    style REC fill:#fff3e0
    style OF fill:#fce4ec
    style EH fill:#ffebee
```"""
    
    print(mermaid_diagram)
    print("\n" + "="*80)


def try_visualize_with_langgraph():
    """Try to generate PNG/HTML using LangGraph's built-in visualization."""
    print("\n" + "="*80)
    print("ATTEMPTING LANGGRAPH VISUALIZATION")
    print("="*80 + "\n")
    
    try:
        graph = create_claim_processing_graph()
        
        # Try to draw ASCII art
        print("📊 ASCII Graph:")
        print("-" * 80)
        try:
            ascii_art = graph.get_graph().draw_ascii()
            print(ascii_art)
            print("-" * 80)
        except Exception as e:
            print(f"Could not generate ASCII (not critical): {e}")
        
        print("\n✅ LangGraph graph created successfully!")
        print(f"Graph type: {type(graph)}")
        print(f"Graph nodes: {list(graph.nodes) if hasattr(graph, 'nodes') else 'N/A'}")
        
    except Exception as e:
        print(f"❌ Error with LangGraph visualization: {e}")
        import traceback
        traceback.print_exc()


def save_mermaid_file():
    """Save Mermaid diagram to file."""
    mermaid_content = """graph TD
    START([START])
    DE["1. DOCUMENT EXTRACTOR<br/>(Extract Clinical Data)"]
    PC["2. POLICY CHECKER<br/>(Find Matching Policies)"]
    CE["3. CLINICAL EVALUATOR<br/>(Medical Necessity)"]
    REC["4. RECOMMENDER<br/>(Decision)"]
    OF["5. OUTPUT FORMATTER<br/>(Format Response)"]
    EH["ERROR HANDLER<br/>(Log Error & Fail)"]
    END_OK([END SUCCESS])
    END_FAIL([END FAILED])
    
    START --> DE
    
    DE -->|Success| PC
    DE -->|Failed| EH
    
    PC -->|Success| CE
    PC -->|Failed| EH
    
    CE -->|Success| REC
    CE -->|Failed| EH
    
    REC -->|Success| OF
    REC -->|Failed| EH
    
    OF --> END_OK
    EH --> END_FAIL
    
    style DE fill:#e1f5ff
    style PC fill:#f3e5f5
    style CE fill:#e8f5e9
    style REC fill:#fff3e0
    style OF fill:#fce4ec
    style EH fill:#ffebee
"""
    
    output_file = Path(__file__).parent / "workflow_diagram.mmd"
    output_file.write_text(mermaid_content, encoding='utf-8')
    print(f"\nSaved Mermaid diagram to: {output_file}")
    print(f"   Open at: https://mermaid.live")
    print(f"   Or view in VS Code with extension: 'Markdown Preview Mermaid Support'")


def main():
    """Generate all visualizations."""
    print("\n")
    print("CLAIMS REVIEW AGENT - WORKFLOW VISUALIZATIONS")
    print("=" * 80)
    
    # ASCII diagram
    visualize_as_ascii()
    
    # Mermaid diagram
    visualize_as_mermaid()
    
    # Save Mermaid file
    save_mermaid_file()
    
    # Try LangGraph visualization
    try_visualize_with_langgraph()
    
    print("\n" + "=" * 80)
    print("VISUALIZATION COMPLETE")
    print("=" * 80)
    print("\nOPTIONS TO VIEW:")
    print("   1. ASCII (above) - see in terminal")
    print("   2. Mermaid (above) - paste into https://mermaid.live")
    print("   3. Mermaid file - workflow_diagram.mmd")
    print("   4. VS Code - install 'Markdown Preview Mermaid Support' extension")
    print("   5. PNG - use Mermaid's export feature")
    print("\n")


if __name__ == "__main__":
    main()
