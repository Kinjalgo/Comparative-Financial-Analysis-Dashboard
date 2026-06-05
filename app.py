import os
import pandas as pd
import plotly.express as px
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="Financial Dashboard", layout="wide")


@st.cache_data
def load_data():
    df = pd.read_csv("financials.csv")

    numeric_cols = [
        'revenue',
        'net_income',
        'operating_income',
        'total_assets',
        'total_debt',
        'shareholder_equity',
        'Operating Margin %',
        'Net Margin %',
        'Debt-to-Equity',
        'YoY Revenue Growth %',
        'comparison_year',
        'year',
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # Hide incomplete rows from the dashboard overview
    df = df[df["revenue"].notna()].copy()

    # Create display_year column from source_file
    if "source_file" in df.columns:
        df["display_year"] = df["source_file"].str.extract(r'(20\d{2})')[0]
    else:
        df["display_year"] = df["year"].astype(str)

    # If comparison_year is missing, fall back to year
    if "comparison_year" not in df.columns:
        df["comparison_year"] = df["year"]

    # Make year labels discrete for charts / legends
    df["comparison_year"] = df["comparison_year"].astype(int).astype(str)

    return df


def call_gemini(prompt: str, temperature: float = 0.1) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "⚠️ API Key missing. Please export GEMINI_API_KEY."

    client = genai.Client(api_key=api_key)
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(temperature=temperature),
        )
        return response.text
    except Exception as e:
        return f"Error: {e}"


def route_question(query: str) -> str:
    prompt = (
        f'Analyze this user question: "{query}"\n'
        'If the question asks to compare metrics, find the highest/lowest numbers, or calculate revenue/margins/profitability, respond with EXACTLY the word: DATA\n'
        'If the question asks "why", "what drove", "risks", "strategy", or requires reading management commentary, respond with EXACTLY the word: RAG\n'
        'Reply with ONLY ONE WORD and no other text.'
    )
    res = call_gemini(prompt).strip().upper()
    return "DATA" if "DATA" in res and "RAG" not in res else "RAG"



def main():
    st.title("📊 Financial Analysis Dashboard")
    st.markdown("Comparative Analysis: NVIDIA | AMD | Intel")

    try:
        df = load_data()
    except FileNotFoundError:
        st.error("⚠️ financials.csv not found. Run metrics.py first.")
        st.stop()

    tab1, tab2 = st.tabs(["Executive Overview", "Financial Q&A"])

    with tab1:
        st.header("Executive Overview")

        format_map = {
            'revenue': '${:,.0f}',
            'net_income': '${:,.0f}',
            'operating_income': '${:,.0f}',
            'total_assets': '${:,.0f}',
            'total_debt': '${:,.0f}',
            'shareholder_equity': '${:,.0f}',
            'Operating Margin %': '{:.2f}%',
            'Net Margin %': '{:.2f}%',
            'Debt-to-Equity': '{:.2f}',
            'YoY Revenue Growth %': '{:.2f}%',
        }
        existing_format_map = {k: v for k, v in format_map.items() if k in df.columns}
        st.dataframe(df.style.format(existing_format_map), use_container_width=True)

        st.divider()

        col1, col2 = st.columns(2)
        with col1:
            fig_rev = px.bar(
                df,
                x="company",
                y="revenue",
                color="display_year",
                barmode="group",
                title="Revenue Comparison",
            )
            st.plotly_chart(fig_rev, use_container_width=True)

        with col2:
            fig_margin = px.bar(
                df,
                x="company",
                y="Operating Margin %",
                color="display_year",
                barmode="group",
                title="Operating Margin Comparison",
            )
            st.plotly_chart(fig_margin, use_container_width=True)

    with tab2:
        st.header("Financial Q&A")
        user_query = st.text_input("Enter your question:")

        if st.button("Submit Question", type="primary"):
            if user_query:
                with st.spinner("Analyzing question..."):
                    try:
                        route = route_question(user_query)

                        if route == "DATA":
                            st.success("🤖 Routed to Metrics Engine (Data Analytics)")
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
                                f"Data: {df[available_cols].to_dict('records')}\nQuestion: {user_query}"
                            )
                            answer = call_gemini(prompt)
                            st.markdown(f"**Metrics Engine Answer:**\n\n{answer}")
                        else:
                            st.success("📚 Routed to RAG Engine (Filing Commentary)")
                            from src.rag import query_rag

                            formatted_query = (
                                "Answer concisely based ONLY on the SEC filings. "
                                "If the answer is unsupported by the filings, explicitly refuse to answer and state "
                                "'I could not find support for that in the available SEC filings.' "
                                "Do not speculate. "
                                f"Question: {user_query}"
                            )
                            response = query_rag(formatted_query)
                            st.markdown(f"**RAG Engine Answer:**\n{response.response}")

                            with st.expander("View Source Citations"):
                                for idx, source in enumerate(response.source_nodes):
                                    fname = source.node.metadata.get('file_name', 'Unknown Document')
                                    page_lbl = source.node.metadata.get('page_label', '')
                                    page_text = f" (Page {page_lbl})" if page_lbl else ""
                                    st.markdown(f"**Source {idx + 1}: {fname}**{page_text}")
                    except Exception as e:
                        if "429" in str(e):
                            st.error("⚠️ The Daily API Quota limit for the free tier has been reached. Please try the Q&A again tomorrow or use a new key.")
                        else:
                            st.error(f"Error querying documents: {e}")


if __name__ == '__main__':
    main()