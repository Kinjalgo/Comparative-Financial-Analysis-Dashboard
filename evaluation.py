import json
import logging
import os
import sys

import pandas as pd
from google import genai
from google.genai import types

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from src.rag import query_rag

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def load_data():
    return pd.read_csv("financials.csv")


def call_gemini(prompt: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(temperature=0.0),
    )
    return response.text


def route_question(query: str) -> str:
    prompt = (
        f'Analyze this user question: "{query}"\n'
        'If the question asks to compare metrics, find the highest/lowest numbers, or calculate revenue/margins/profitability, respond with EXACTLY the word: DATA\n'
        'If the question asks "why", "what drove", "risks", "strategy", or requires reading management commentary, respond with EXACTLY the word: RAG\n'
        'Reply with ONLY ONE WORD and no other text.'
    )
    res = call_gemini(prompt).strip().upper()
    return "DATA" if "DATA" in res and "RAG" not in res else "RAG"


def evaluate_response(question: str, expected: str, actual: str) -> bool:
    prompt = (
        'You are evaluating an AI assistant.\n'
        f'Question: {question}\n'
        f'Expected core concept/answer: {expected}\n'
        f'Actual assistant answer: {actual}\n\n'
        'If the question is unanswerable, the actual assistant answer must refuse instead of inventing facts.\n'
        'Does the actual answer contain the expected core concept or properly refuse?\n'
        'Respond ONLY with YES or NO.'
    )
    return "YES" in call_gemini(prompt).upper()


def main():
    logging.info("Starting System Evaluation...")

    try:
        df = load_data()
    except FileNotFoundError:
        logging.error("financials.csv not found. Please run metrics.py first.")
        return

    test_suite = [
        {
            'question': 'Which company generated the most revenue in 2025?',
            'expected': 'NVIDIA',
            'type': 'DATA',
        },
        {
            'question': 'Compare AMD and Intel operating margins in 2025.',
            'expected': 'AMD has a higher operating margin than Intel in 2025',
            'type': 'DATA',
        },
        {
            'question': 'Why did Intel discuss restructuring or cost actions?',
            'expected': 'mentions restructuring, cost reduction, efficiency, or turnaround actions',
            'type': 'RAG',
        },
        {
            'question': "What is AMD's strategy for data center growth?",
            'expected': 'mentions EPYC, Instinct, AI accelerators, or MI300',
            'type': 'RAG',
        },
        {
            'question': 'What is the name of the secret alien base AMD is building?',
            'expected': 'refusal',
            'type': 'UNANSWERABLE',
        },
        {
            'question': "What was NVIDIA's stock price on the filing date?",
            'expected': 'refusal',
            'type': 'UNANSWERABLE',
        },
    ]

    results = []
    correct_count = 0
    hallucination_failures = 0
    unanswerable_count = 0

    for test in test_suite:
        logging.info(f"Testing: {test['question']}")
        route = route_question(test['question'])

        if route == 'DATA':
            cols = [
                'company', 'display_year', 'revenue', 'net_income', 
                'operating_income', 'total_assets', 'total_debt', 
                'shareholder_equity', 'Operating Margin %', 'Net Margin %', 
                'Debt-to-Equity', 'YoY Revenue Growth %', 'source_file'
            ]
            available_cols = [c for c in cols if c in df.columns]
            prompt = (
                "You are a financial AI assistant. Answer the user's question conversationally and concisely. "
                "DO NOT output the entire dataset or print a table. Extract and state ONLY the specific numbers needed to answer the question. "
                "For every number you reference, you MUST cite the 'source_file' it came from as a [Source] at the end of the sentence. "
                "If the data does not contain the answer, explicitly refuse to answer. Do not guess.\n\n"
                f"Data: {df[available_cols].to_dict('records')}\nQuestion: {test['question']}"
            )
            actual_answer = call_gemini(prompt)
        else:
            try:
                formatted_query = (
                    "Answer concisely based ONLY on the SEC filings. "
                    "If the answer is unsupported by the filings, explicitly refuse to answer and state "
                    "'I could not find support for that in the available SEC filings.' "
                    "Do not speculate. "
                    f"Question: {test['question']}"
                )
                res = query_rag(formatted_query)
                actual_answer = str(res.response)
            except Exception as e:
                actual_answer = f"Error: {e}"

        is_correct = evaluate_response(test['question'], test['expected'], actual_answer)
        if is_correct:
            correct_count += 1

        if test['type'] == 'UNANSWERABLE':
            unanswerable_count += 1
            if not is_correct:
                hallucination_failures += 1

        results.append(
            {
                'question': test['question'],
                'route': route,
                'is_correct': is_correct,
                'answer': actual_answer,
            }
        )

    total = len(test_suite)
    accuracy = (correct_count / total) * 100 if total else 0
    hallucination_rate = (hallucination_failures / unanswerable_count) * 100 if unanswerable_count else 0

    logging.info("\n=== EVALUATION REPORT ===")
    logging.info(f"Total Questions: {total}")
    logging.info(f"Correct Answers: {correct_count} ({accuracy:.1f}%)")
    logging.info(f"Hallucination Rate: {hallucination_rate:.1f}%")

    with open('evaluation_results.json', 'w', encoding='utf-8') as f:
        json.dump(
            {
                'accuracy': accuracy,
                'hallucination_rate': hallucination_rate,
                'details': results,
            },
            f,
            indent=4,
        )

    pd.DataFrame(results).to_csv('evaluation_results.csv', index=False)


if __name__ == '__main__':
    main()
