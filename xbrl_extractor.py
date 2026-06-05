import email
import logging
import re
from datetime import datetime
from email.policy import default
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

FLOW_TAG_PRIORITY = {
    'revenue': [
        'us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax',
        'us-gaap:SalesRevenueNet',
        'us-gaap:Revenues',
    ],
    'net_income': [
        'us-gaap:NetIncomeLoss',
        'us-gaap:ProfitLoss',
    ],
    'operating_income': [
        'us-gaap:OperatingIncomeLoss',
    ],
}

INSTANT_TAG_PRIORITY = {
    'total_assets': [
        'us-gaap:Assets',
    ],
    'shareholder_equity': [
        'us-gaap:StockholdersEquity',
        'us-gaap:StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest',
    ],
}

DEBT_LONG_TAGS = [
    'us-gaap:LongTermDebtAndFinanceLeaseObligations',
    'us-gaap:LongTermDebtNoncurrent',
    'us-gaap:LongTermDebt',
]

DEBT_SHORT_TAGS = [
    'us-gaap:LongTermDebtCurrent',
    'us-gaap:LongTermDebtAndCapitalLeaseObligationsCurrent',
    'us-gaap:ShortTermBorrowings',
    'us-gaap:ShortTermDebt',
    'us-gaap:CommercialPaper',
    'us-gaap:CurrentPortionOfLongTermDebt',
]

DEI_YEAR_TAGS = ['dei:DocumentFiscalYearFocus']
DEI_PERIOD_END_TAGS = ['dei:DocumentPeriodEndDate']
COMPANY_NAME_TAGS = ['dei:EntityRegistrantName']

def infer_comparison_year(file_path: Path):
    """
    For dashboard display only.
    Uses the year in the filename, e.g.:
    nvidia_2025.mhtml -> 2025
    amd_2024.mhtml -> 2024
    """
    match = re.search(r'(20\d{2})', file_path.stem)
    return int(match.group(1)) if match else None


def normalize_company_name(raw_name: str, file_path: Path):
    if not raw_name:
        raw_name = file_path.stem.split('_')[0]

    name = raw_name.upper().strip()

    if "ADVANCED MICRO DEVICES" in name:
        return "AMD"
    if "INTEL" in name:
        return "Intel"
    if "NVIDIA" in name:
        return "NVIDIA"
    return raw_name.strip()

def parse_date(value: str):
    if not value:
        return None
    value = value.strip()[:10]
    for fmt in ('%Y-%m-%d', '%Y/%m/%d'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def parse_number(raw_text: str, scale: str = '0', sign: str = None):
    if raw_text is None:
        return None

    text = raw_text.strip().replace(',', '').replace('$', '')
    text = text.replace('\u2212', '-')  # unicode minus
    text = text.replace('\u2014', '')   # em dash
    text = text.replace('\u2013', '')   # en dash

    if not text or text in {'-', '—', '–'}:
        return None

    negative = False
    if text.startswith('(') and text.endswith(')'):
        negative = True
        text = text[1:-1]

    try:
        value = float(text)
    except ValueError:
        return None

    try:
        scale_int = int(scale or '0')
    except ValueError:
        scale_int = 0

    value *= 10 ** scale_int

    if negative or sign == '-':
        value *= -1

    return value


def read_html(file_path: Path) -> str:
    suffix = file_path.suffix.lower()
    if suffix in {'.mhtml', '.mht'}:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            msg = email.message_from_file(f, policy=default)
        for part in msg.walk():
            if part.get_content_type() == 'text/html':
                return part.get_content()
    return file_path.read_text(encoding='utf-8', errors='ignore')


def get_attr_case_insensitive(tag, attr_name: str):
    for key, value in tag.attrs.items():
        if key.lower() == attr_name.lower():
            return value
    return None


def parse_contexts(soup: BeautifulSoup):
    contexts = {}
    for ctx in soup.find_all(lambda tag: tag.name and tag.name.lower().endswith('context')):
        ctx_id = get_attr_case_insensitive(ctx, 'id')
        if not ctx_id:
            continue

        instant_el = ctx.find(lambda tag: tag.name and tag.name.lower().endswith('instant'))
        start_el = ctx.find(lambda tag: tag.name and tag.name.lower().endswith('startdate'))
        end_el = ctx.find(lambda tag: tag.name and tag.name.lower().endswith('enddate'))

        instant = parse_date(instant_el.get_text(' ', strip=True)) if instant_el else None
        start = parse_date(start_el.get_text(' ', strip=True)) if start_el else None
        end = parse_date(end_el.get_text(' ', strip=True)) if end_el else None

        context_type = None
        duration_days = None
        if instant:
            context_type = 'instant'
        elif start and end:
            context_type = 'duration'
            duration_days = (end - start).days

        contexts[ctx_id] = {
            'id': ctx_id,
            'type': context_type,
            'instant': instant,
            'start': start,
            'end': end,
            'duration_days': duration_days,
        }
    return contexts


def parse_all_facts(soup: BeautifulSoup, contexts: dict):
    facts = []

    def is_ix_fact(tag):
        if not tag.name:
            return False
        name = tag.name.lower()
        return 'nonfraction' in name or 'nonnumeric' in name

    for tag in soup.find_all(is_ix_fact):
        metric_name = get_attr_case_insensitive(tag, 'name')
        context_ref = get_attr_case_insensitive(tag, 'contextref')
        if not metric_name or not context_ref or context_ref not in contexts:
            continue

        text = tag.get_text(' ', strip=True)
        scale = get_attr_case_insensitive(tag, 'scale') or '0'
        sign = get_attr_case_insensitive(tag, 'sign')
        value = parse_number(text, scale=scale, sign=sign)

        facts.append({
            'name': metric_name,
            'name_lower': metric_name.lower(),
            'contextref': context_ref,
            'text': text,
            'value': value,
            'context': contexts[context_ref],
        })

    return facts


def get_first_dei_value(facts: list, candidate_tags: list):
    candidate_lower = {x.lower() for x in candidate_tags}
    for fact in facts:
        if fact['name_lower'] in candidate_lower and fact['text']:
            return fact['text']
    return None


def infer_target_year(file_path: Path, facts: list):
    dei_year = get_first_dei_value(facts, DEI_YEAR_TAGS)
    if dei_year:
        match = re.search(r'(20\d{2})', dei_year)
        if match:
            return int(match.group(1))

    file_match = re.search(r'(20\d{2})', file_path.stem)
    if file_match:
        return int(file_match.group(1))
    return None


def infer_target_period_end(facts: list, target_year: int = None):
    dei_period_end = get_first_dei_value(facts, DEI_PERIOD_END_TAGS)
    if dei_period_end:
        date_val = parse_date(dei_period_end)
        if date_val:
            return date_val

    annual_duration_ends = []
    for fact in facts:
        ctx = fact['context']
        if ctx.get('type') == 'duration' and ctx.get('end') and ctx.get('duration_days') is not None:
            if 300 <= ctx['duration_days'] <= 380:
                if target_year is None or ctx['end'].year == target_year:
                    annual_duration_ends.append(ctx['end'])
    if annual_duration_ends:
        return max(annual_duration_ends)

    instant_dates = []
    for fact in facts:
        ctx = fact['context']
        if ctx.get('type') == 'instant' and ctx.get('instant'):
            if target_year is None or ctx['instant'].year == target_year:
                instant_dates.append(ctx['instant'])
    if instant_dates:
        return max(instant_dates)

    return None


def pick_flow_fact(facts: list, candidate_tags: list, target_period_end):
    if target_period_end is None:
        return None

    for tag_name in [x.lower() for x in candidate_tags]:
        tag_facts = []
        for fact in facts:
            ctx = fact['context']
            if fact['name_lower'] != tag_name:
                continue
            if fact['value'] is None:
                continue
            if ctx.get('type') != 'duration':
                continue
            if ctx.get('end') != target_period_end:
                continue
            if ctx.get('duration_days') is None or not (300 <= ctx['duration_days'] <= 380):
                continue
            tag_facts.append(fact)

        if tag_facts:
            tag_facts.sort(
                key=lambda x: (x['context']['duration_days'], x['context']['start'] or target_period_end),
                reverse=True,
            )
            return tag_facts[0]

    return None


def pick_instant_fact(facts: list, candidate_tags: list, target_period_end):
    if target_period_end is None:
        return None

    for tag_name in [x.lower() for x in candidate_tags]:
        tag_facts = []
        for fact in facts:
            ctx = fact['context']
            if fact['name_lower'] != tag_name:
                continue
            if fact['value'] is None:
                continue
            if ctx.get('type') != 'instant':
                continue
            if ctx.get('instant') != target_period_end:
                continue
            tag_facts.append(fact)

        if tag_facts:
            return tag_facts[0]

    return None


def compute_total_debt(facts: list, target_period_end):
    long_fact = pick_instant_fact(facts, DEBT_LONG_TAGS, target_period_end)
    short_fact = pick_instant_fact(facts, DEBT_SHORT_TAGS, target_period_end)

    if not long_fact and not short_fact:
        return None, None

    debt_value = (long_fact['value'] if long_fact else 0) + (short_fact['value'] if short_fact else 0)
    tags = []
    if long_fact:
        tags.append(long_fact['name'])
    if short_fact:
        tags.append(short_fact['name'])
    return debt_value, ' + '.join(tags)


def extract_financials(file_path: Path):
    html = read_html(file_path)
    soup = BeautifulSoup(html, 'html.parser')

    contexts = parse_contexts(soup)
    facts = parse_all_facts(soup, contexts)

    target_year = infer_target_year(file_path, facts)
    target_period_end = infer_target_period_end(facts, target_year)

    company_name = get_first_dei_value(facts, COMPANY_NAME_TAGS)
    if not company_name:
        company_name = file_path.stem.split('_')[0]

    revenue_fact = pick_flow_fact(facts, FLOW_TAG_PRIORITY['revenue'], target_period_end)
    net_income_fact = pick_flow_fact(facts, FLOW_TAG_PRIORITY['net_income'], target_period_end)
    operating_income_fact = pick_flow_fact(facts, FLOW_TAG_PRIORITY['operating_income'], target_period_end)

    assets_fact = pick_instant_fact(facts, INSTANT_TAG_PRIORITY['total_assets'], target_period_end)
    equity_fact = pick_instant_fact(facts, INSTANT_TAG_PRIORITY['shareholder_equity'], target_period_end)
    total_debt, total_debt_tags = compute_total_debt(facts, target_period_end)

    if target_period_end is None:
        logging.warning(f"No target period end found for {file_path.name}; returning null financial values.")

    row = {
        'company': company_name,
        'year': target_year,
        'revenue': revenue_fact['value'] if revenue_fact else None,
        'net_income': net_income_fact['value'] if net_income_fact else None,
        'operating_income': operating_income_fact['value'] if operating_income_fact else None,
        'total_assets': assets_fact['value'] if assets_fact else None,
        'total_debt': total_debt,
        'shareholder_equity': equity_fact['value'] if equity_fact else None,
        'source_file': file_path.name,
        'source_tag_revenue': revenue_fact['name'] if revenue_fact else None,
        'source_tag_net_income': net_income_fact['name'] if net_income_fact else None,
        'source_tag_operating_income': operating_income_fact['name'] if operating_income_fact else None,
        'source_tag_total_assets': assets_fact['name'] if assets_fact else None,
        'source_tag_total_debt': total_debt_tags,
        'source_tag_shareholder_equity': equity_fact['name'] if equity_fact else None,
        'source_period_end': target_period_end.isoformat() if target_period_end else None,
        'extraction_method': 'Deterministic iXBRL',
    }

    logging.info(
        "Extracted %s | year=%s | file=%s | period_end=%s | revenue=%s | net_income=%s | operating_income=%s",
        row.get('company'),
        row.get('year'),
        row.get('source_file'),
        row.get('source_period_end'),
        row.get('revenue'),
        row.get('net_income'),
        row.get('operating_income'),
    )

    if row.get('year') and target_period_end and row['year'] != target_period_end.year:
        logging.warning(
            "Year mismatch warning for %s: target_year=%s but target_period_end=%s",
            file_path.name,
            row.get('year'),
            row.get('source_period_end'),
        )

    return row


def add_derived_metrics(df: pd.DataFrame) -> pd.DataFrame:
    numeric_cols = [
        'revenue',
        'net_income',
        'operating_income',
        'total_assets',
        'total_debt',
        'shareholder_equity',
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')

    df['Operating Margin %'] = (df['operating_income'] / df['revenue']) * 100
    df['Net Margin %'] = (df['net_income'] / df['revenue']) * 100
    df['Debt-to-Equity'] = df['total_debt'] / df['shareholder_equity']

    df = df.sort_values(['company', 'year'])
    df['YoY Revenue Growth %'] = df.groupby('company')['revenue'].pct_change() * 100
    return df


def extract_all_filings(data_dir: Path, output_csv: Path) -> pd.DataFrame:
    patterns = ['*.htm', '*.html', '*.mhtml', '*.mht']
    files = []
    for pattern in patterns:
        files.extend(data_dir.glob(pattern))

    rows = []
    for file_path in sorted(files):
        rows.append(extract_financials(file_path))

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df = add_derived_metrics(df)
    df = df.sort_values(['company', 'year'], ascending=[True, False])
    df.to_csv(output_csv, index=False)
    return df


def main():
    data_dir = Path.cwd() / 'data'
    output_csv = Path.cwd() / 'financials.csv'
    df = extract_all_filings(data_dir, output_csv)
    if df.empty:
        logging.warning('No financial data was successfully extracted.')
    else:
        logging.info(f'Successfully generated {output_csv.name} using deterministic extraction.')
        print(df.to_string(index=False))


if __name__ == '__main__':
    main()