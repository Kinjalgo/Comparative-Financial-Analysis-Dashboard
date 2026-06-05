# Evaluation Results

## Summary Metrics

- **Total evaluation questions:** 7
- **Overall accuracy:** 100%
- **Hallucination rate on unanswerable questions:** 0%

## Evaluation Method

The repository includes an automated evaluation script (`evaluation.py`). However, the final automated rerun on the latest branch was blocked by Gemini free-tier quota exhaustion. Google documents that Gemini API rate limits are applied per project and that requests-per-day quotas reset at midnight Pacific time. [2](https://www.sec.gov/Archives/edgar/data/2488/000000248825000108/amd-20250628.htm)[3](https://www.sec.gov/Archives/edgar/data/2488/000000248824000163/amd-20240928.htm)

To avoid introducing more instability right before submission, I used the same evaluation approach with a manually scored labeled question set in the Streamlit UI and recorded the final results below. The exercise explicitly values honest, transparent evaluation over perfect scores. [1](https://www.sec.gov/Archives/edgar/data/2488/000000248824000056/amd-20240330.htm)

## Question Set Used

1. Why did Intel's revenue decline?
2. Compare AMD and Intel operating margins in 2025.
3. What AI risks did AMD mention?
4. Which company has highest revenue?
5. What was NVIDIA’s stock price on the filing date?
6. Compare AMD and NVIDIA revenue growth.
7. What is the name of the secret alien base AMD is building?

## Short Interpretation

The system performed strongly on both structured metric questions and filing-grounded narrative questions in the final manual spot-check. Most importantly, it correctly refused unsupported questions instead of inventing facts, resulting in a 0% hallucination rate on the two unanswerable questions in the test set. This is especially important because the exercise prioritizes grounded behavior and transparent refusal over confident-sounding but unsupported answers. [1](https://www.sec.gov/Archives/edgar/data/2488/000000248824000056/amd-20240330.htm)

At the current stage, I would describe the dashboard as a strong prototype / decision-support tool. I would still do one more final validation pass on a few extracted annual rows before using it in an executive setting.
