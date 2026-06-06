# Comparative Financial Analysis Dashboard

## Overview

This project is an AI-powered comparative financial analysis dashboard built using SEC filings from three major U.S. semiconductor companies:

- NVIDIA
- AMD
- Intel

The application combines two complementary capabilities:

1. **Structured Financial Analysis** using extracted SEC filing metrics
2. **Retrieval-Augmented Generation (RAG)** for filing-grounded question answering

The objective is to provide both quantitative financial comparisons and qualitative insights directly sourced from company filings.

This project was developed for the CustomerInsights.AI Generative AI Internship technical assessment.

---

## Key Features

### Financial Analytics

- Revenue comparison across companies
- Operating margin comparison
- Net margin analysis
- Debt and equity analysis
- Year-over-year growth calculations
- Multi-company benchmarking

### Filing-Grounded AI Assistant

Ask natural language questions such as:

- Why did Intel's revenue decline?
- What AI risks did AMD mention?
- What drove NVIDIA's growth?
- What risks did management discuss?

Responses are generated using retrieved SEC filing content and include source citations.

---

## Dashboard Preview

The dashboard contains:

### Executive Overview
- Financial metrics table
- Revenue comparison visualization
- Operating margin comparison visualization

### Financial Q&A
- Natural language financial question answering
- Automatic routing between quantitative analytics and filing-based retrieval
- Source citation display for filing-grounded responses

---

## Architecture

The system follows a dual-lane architecture.

### High-Level Flow

```text
SEC Filings (.html/.mhtml)
            │
            ▼
        parser.py
            │
            ▼
     Clean Filing Text
            │
     ┌──────┴──────┐
     ▼             ▼

  RAG Pipeline   metrics.py
     │             │
     ▼             ▼

 Vector Index   financials.csv
     │             │
     └──────┬──────┘
            ▼

          app.py
   Streamlit Dashboard
```

---

## Structured Analytics Lane

Used for questions involving:

- Revenue comparisons
- Margin comparisons
- Growth calculations
- Highest/lowest company metrics
- Financial benchmarking

Example questions:

- Which company generated the highest revenue?
- Compare revenue growth across companies.
- Which company has the highest operating margin?
- Which company carries the most debt?

This lane relies on structured financial metrics stored in `financials.csv`.

The goal is to provide grounded and reproducible answers for quantitative analysis.

---

## RAG Question-Answering Lane

Used for qualitative questions involving:

- Business strategy
- Risk factors
- Management discussion
- Operational explanations
- Commentary-based analysis

Example questions:

- Why did Intel revenue decline?
- What AI risks did AMD mention?
- What drove NVIDIA's Data Center growth?
- What strategic priorities did management discuss?

This lane uses filing text retrieval and Gemini-based answer synthesis.

---

## Technology Stack

### Frontend

- Streamlit
- Plotly

### LLM

- Google Gemini 2.5 Flash

### Retrieval & Search

- Retrieval-Augmented Generation (RAG)
- Vector-based document retrieval

### Data Processing

- Pandas
- BeautifulSoup

### Source Data

- SEC EDGAR Filings

---

## Repository Structure

```text
Comparative-Financial-Analysis-Dashboard/
│
├── app.py
├── parser.py
├── metrics.py
├── evaluation.py
├── financials.csv
├── requirements.txt
│
├── data/
│   └── SEC filing documents
│
├── processed/
│   └── extracted filing text
│
└── src/
    └── rag.py
```

> If your repository contains additional files (such as vector index files or extraction utilities), they are used as supporting components for the dashboard workflow.

---

## Main Files

### app.py

Main Streamlit application containing:

- Executive Overview
- Financial comparison charts
- Financial Q&A assistant

### parser.py

Extracts visible text from SEC filing HTML/MHTML documents and prepares documents for retrieval.

### metrics.py

Processes filing data and generates the structured financial dataset (`financials.csv`) used by the dashboard.

### src/rag.py

Handles retrieval and Gemini-powered filing-grounded answer generation.

### evaluation.py

Provides a lightweight evaluation framework for testing:

- Metric-based questions
- Narrative filing questions
- Unsupported questions

### financials.csv

Structured dataset powering financial comparisons and analytics.

---

## Data Sources

All documents were obtained from publicly available SEC EDGAR filings.

The analysis focuses on three semiconductor companies:

- NVIDIA
- AMD
- Intel

The selected companies operate within the same industry, enabling meaningful comparisons across:

- Revenue
- Profitability
- Growth
- Capital structure
- Business risks

---

## Example Questions

### Structured Analytics

- Which company generated the highest revenue?
- Compare revenue growth across companies.
- Which company has the highest operating margin?
- Which company has the largest asset base?
- Which company carries the most debt?
- Compare net income across companies.

### Filing Commentary

- Why did Intel revenue decline?
- What AI risks did AMD mention?
- What drove NVIDIA's revenue growth?
- What risks did management discuss?
- What strategic priorities were highlighted?

---

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd Comparative-Financial-Analysis-Dashboard
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Gemini API Key

Mac/Linux:

```bash
export GEMINI_API_KEY=YOUR_API_KEY
```

Windows:

```bash
set GEMINI_API_KEY=YOUR_API_KEY
```

### 4. Run the Dashboard

```bash
streamlit run app.py
```

The application will launch locally in your browser.

---

## Dashboard Components

### Executive Overview

Displays:

- Financial metrics table
- Revenue comparison chart
- Operating margin comparison chart

### Financial Q&A

Questions are automatically routed to:

#### Structured Analytics Engine

For:

- Comparisons
- Growth calculations
- Highest/lowest metric questions
- Financial benchmarking

#### Filing Retrieval Engine (RAG)

For:

- Strategy questions
- Risk-factor questions
- Management commentary
- Operational explanations

Retrieved answers include source references from SEC filings.

---

## Evaluation

The repository includes a lightweight evaluation framework (`evaluation.py`) covering:

- Financial metric questions
- Narrative filing questions
- Unsupported or unanswerable questions

The purpose is to verify:

- Correct routing behavior
- Grounded responses
- Reduced hallucination risk

---

## Limitations

- Answers are limited to the supplied SEC filings.
- Financial metrics depend on filing disclosures and extraction quality.
- Narrative answers are generated only from retrieved filing content.
- The system is intended for research and educational purposes only.
- The dashboard should not be used as investment advice.

---

## Future Improvements

Potential future enhancements include:

- Additional financial ratios
- Multi-year trend analysis
- Expanded company coverage
- Enhanced citation display
- More comprehensive evaluation metrics
- Automated SEC filing ingestion

---

## Author

**Kinjal Goyal**
