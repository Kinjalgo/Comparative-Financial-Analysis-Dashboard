# Comparative Financial Analysis Dashboard

## Overview

This project is a Streamlit-based comparative financial analysis dashboard for three U.S. semiconductor companies:

- NVIDIA
- AMD
- Intel

It combines two capabilities:

1. **Structured financial analysis** using deterministically extracted SEC filing metrics
2. **RAG-based filing Q&A** for management commentary, risks, and qualitative explanations

The system was built for the CustomerInsights.AI AI Engineer / GenAI Intern take-home exercise. The assignment emphasizes not only a working dashboard + chatbot, but also grounded numbers, transparent evaluation, and honest communication of limitations. [1](https://ubuffalo-my.sharepoint.com/personal/kinjalgo_buffalo_edu/Documents/Microsoft%20Copilot%20Chat%20Files/CustomerInsights.AI%20%E2%80%93%20Gen%20AI%20Intern%20Project.pdf)

---

## Architecture

The project uses a two-lane architecture:

### 1. Structured metrics lane
Used for:
- revenue comparison
- operating margin comparison
- net margin
- debt-to-equity
- YoY growth calculations
- direct “which company / compare / highest / lowest / growth” questions

This lane relies on deterministic extraction from filing HTML / MHTML / Inline XBRL facts rather than asking an LLM to select accounting numbers from flattened filing text. The exercise explicitly prioritizes verifiable, grounded numbers and traceability to source documents. [1](https://ubuffalo-my.sharepoint.com/personal/kinjalgo_buffalo_edu/Documents/Microsoft%20Copilot%20Chat%20Files/CustomerInsights.AI%20%E2%80%93%20Gen%20AI%20Intern%20Project.pdf)

### 2. RAG lane
Used for:
- “why” questions
- strategy questions
- risk-factor questions
- management commentary explanations

This lane uses processed filing text + vector retrieval + Gemini answer synthesis.

---

## Main Files

- `parser.py`  
  Extracts clean visible text from SEC filing files for retrieval.

- `xbrl_extractor.py`  
  Deterministically extracts structured annual metrics from filing HTML/MHTML using filing contexts and Inline XBRL facts.

- `metrics.py`  
  Runs the deterministic extractor and regenerates `financials.csv`.

- `app.py`  
  Streamlit dashboard for comparison charts and financial Q&A.

- `src/rag.py`  
  Retrieval/indexing + Gemini answer generation for filing-grounded commentary.

- `evaluation.py`  
  Lightweight evaluation script for metric questions, narrative questions, and unsupported questions.

- `financials.csv`  
  The extracted metrics dataset used by the dashboard.

---

## Data Sources

All documents used are public SEC filings obtained from SEC EDGAR.

The selected corpus focuses on semiconductor peers:
- AMD
- Intel
- NVIDIA

This matches the exercise guidance to choose 3–5 public U.S. competitors in the same sector so that comparisons are meaningful. [1](https://ubuffalo-my.sharepoint.com/personal/kinjalgo_buffalo_edu/Documents/Microsoft%20Copilot%20Chat%20Files/CustomerInsights.AI%20%E2%80%93%20Gen%20AI%20Intern%20Project.pdf)

---

## How to Run

### 1. Install dependencies

```bash
pip install -r requirements.txt
