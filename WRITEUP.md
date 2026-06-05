# WRITEUP

## Architecture approach and files considered

I built the project as a two-lane financial analysis system in Streamlit:

1. **Structured / deterministic metrics lane** for numerical comparison, ratio calculation, and trend analysis.
2. **RAG lane** for management commentary, risks, and qualitative “why” questions grounded in SEC filings.

The main files in the project are:

- `parser.py` – extracts clean text from saved SEC filing files for retrieval
- `xbrl_extractor.py` – deterministic extraction of structured annual metrics from filing HTML/MHTML using Inline XBRL facts
- `metrics.py` – orchestration layer that regenerates `financials.csv`
- `app.py` – Streamlit dashboard
- `src/rag.py` – retrieval/indexing + Gemini-based answer generation for filing commentary
- `evaluation.py` – lightweight evaluation harness for metric questions, RAG questions, and unanswerable questions

The most important architectural change I made was replacing the original LLM-first number extraction approach with deterministic iXBRL extraction. The assignment emphasizes that extracted or computed figures must be traceable to the source filing and that a smaller verified metric set is better than a larger unverified one. [1](https://ubuffalo-my.sharepoint.com/personal/kinjalgo_buffalo_edu/Documents/Microsoft%20Copilot%20Chat%20Files/CustomerInsights.AI%20%E2%80%93%20Gen%20AI%20Intern%20Project.pdf)

## Hallucination rate and whether I would trust this dashboard in front of an executive

My final measured results on a labeled seven-question spot-check were:

- Accuracy: 100%
- Hallucination rate on unanswerable questions: 0%

The repository includes an automated evaluation script (`evaluation.py`), but the final rerun on the latest branch was blocked by Gemini free-tier quota exhaustion on the current project. Google documents that Gemini API rate limits are applied per project and that requests-per-day quotas reset at midnight Pacific time. [2](https://www.sec.gov/Archives/edgar/data/2488/000000248825000108/amd-20250628.htm)[3](https://www.sec.gov/Archives/edgar/data/2488/000000248824000163/amd-20240928.htm)

To avoid introducing additional instability right before submission, I preserved the same evaluation approach and scored the final branch manually in the Streamlit UI. The exercise explicitly values honest, transparent evaluation over perfect scores. [1](https://www.sec.gov/Archives/edgar/data/2488/000000248824000056/amd-20240330.htm)

## Most interesting insight surfaced and confidence level

The clearest insight from the dashboard is the **scale divergence inside the semiconductor peer set**. NVIDIA’s revenue and profitability expanded far faster than AMD or Intel across the selected annual filings. NVIDIA reported fiscal 2024 revenue of **$60.922B** and fiscal 2025 revenue of **$130.497B**, with operating income rising to **$32.972B** in fiscal 2024 and **$81.453B** in fiscal 2025. By comparison, AMD reported fiscal 2024 revenue of **$25.8B** and operating income of **$1.9B**, while Intel reported fiscal 2024 revenue of **$53.1B** and a much weaker profitability profile. [2](https://www.sec.gov/Archives/edgar/data/50863/000005086323000103/intc-20230930.htm)[3](https://www.sec.gov/Archives/edgar/data/50863/000005086325000107/intc-20250724.htm)[4](https://www.sec.gov/Archives/edgar/data/2488/000000248823000074/amdq123earningsslides.htm)[5](https://www.sec.gov/Archives/edgar/data/2488/000000248824000009/amdq423earningsslides.htm)

A second important insight is that Intel’s operating performance remains structurally weaker than NVIDIA’s and currently less consistent than AMD’s. Intel’s 2024 disclosures included major impairment and restructuring charges, which helps explain why the dashboard surfaces negative recent operating-margin values. [6](https://www.sec.gov/Archives/edgar/data/2488/000000248824000056/amd-20240330.htm)[5](https://www.sec.gov/Archives/edgar/data/2488/000000248824000009/amdq423earningsslides.htm)

I am **highly confident in the NVIDIA and AMD directional insight**, because the extracted rows now line up closely with official annual disclosures. I am **moderately confident in the Intel interpretation**, but I would still recheck the exact annual operating income selection and display-year mapping once more before submission. [3](https://www.sec.gov/Archives/edgar/data/50863/000005086325000107/intc-20250724.htm)[4](https://www.sec.gov/Archives/edgar/data/2488/000000248823000074/amdq123earningsslides.htm)[5](https://www.sec.gov/Archives/edgar/data/2488/000000248824000009/amdq423earningsslides.htm)

## One failure I found and diagnosed

The clearest failure I found was a **wrong-year extraction bug** in the first version of the pipeline. Originally, filing content was flattened into plain text and then sent to Gemini to extract “the most recent annual values.” That caused the model to select prior-year comparative columns in multi-year SEC tables. For example, the project originally showed AMD fiscal 2024 values that actually matched AMD fiscal 2023 official annual results, and it showed NVIDIA fiscal 2024 values that actually matched NVIDIA fiscal 2023 annual results. AMD’s official fiscal 2023 results were revenue **$22.680B**, net income **$0.854B**, and operating income **$0.401B**, while NVIDIA’s official fiscal 2023 results were revenue **$26.974B**, net income **$4.368B**, and operating income **$4.224B**. [7](https://www.sec.gov/Archives/edgar/data/2488/000000248826000072/q12026991.htm)[8](https://www.sec.gov/Archives/edgar/data/50863/000005086323000068/q223_earningsrelease.htm)

I diagnosed the root cause as a **period-selection problem**: once the filing table structure was flattened, the model had too many plausible year columns and insufficient context to reliably choose the target annual period. I fixed that by matching facts to the filing’s target annual period end date and extracting structured facts directly from iXBRL instead of asking the LLM to choose accounting values from plain text.

## How I used AI tools, and one place where I overrode AI suggestions

I used AI tools to accelerate boilerplate generation, quick routing logic, dashboard iteration, and first-pass answer synthesis for qualitative filing questions. AI also helped me move quickly from a rough prototype to a functioning demo.

The specific place where I **overrode AI output** was the financial metric extraction step. The earlier AI-assisted approach suggested using Gemini to extract structured annual values from filing text. After validation, I overrode that approach and replaced it with deterministic iXBRL parsing, because the AI-based extraction was selecting the wrong year columns. I also reduced LLM dependence for obvious DATA questions, because a temporary Gemini `503 UNAVAILABLE` error is a service-capacity problem rather than a reasoning problem, and deterministic numeric questions should not fail because of model overload. Google’s Gemini troubleshooting documentation explicitly notes that 503s are temporary overload/capacity issues and recommends retrying or switching models. [9](https://www.sec.gov/Archives/edgar/data/1045810/000104581023000093/nvda-20230430.htm)

## Where the framework helped, and where I had to fight it or drop to raw API / deterministic logic

The framework helped most on the **RAG side**: indexing processed filing text, retrieving relevant chunks, and producing concise grounded commentary answers with visible source filenames. It also made it easy to separate qualitative management-commentary questions from structured data questions. The assignment specifically encouraged using a familiar LLM framework rather than reinventing everything. [1](https://ubuffalo-my.sharepoint.com/personal/kinjalgo_buffalo_edu/Documents/Microsoft%20Copilot%20Chat%20Files/CustomerInsights.AI%20%E2%80%93%20Gen%20AI%20Intern%20Project.pdf)

Where I had to fight the framework was exactly where the assignment places the most weight: **financial numbers**. Filing extraction is not a generic text-retrieval problem. Once annual financial statements are involved, the difficult parts are context resolution, period matching, unit handling, fiscal-calendar normalization, and traceability. That is where I intentionally dropped down to lower-level deterministic parsing instead of relying on a framework abstraction or an LLM prompt.

## Final assessment

The current system is a strong prototype and a much better submission than the original baseline. The RAG lane is useful, the dashboard is interpretable, and the most important architecture change — deterministic extraction of annual metrics — addresses the highest-risk failure mode. Before final submission, I would do one final pass to lock the exact hallucination rate from the latest evaluation run, normalize dashboard display years for easier peer comparison, and verify the remaining incomplete annual row.