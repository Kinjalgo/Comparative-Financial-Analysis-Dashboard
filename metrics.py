import logging
from pathlib import Path

from xbrl_extractor import extract_all_filings

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def main():
    base_dir = Path.cwd()
    data_dir = base_dir / 'data'
    output_file = base_dir / 'financials.csv'

    if not data_dir.exists():
        logging.error(f"Data directory not found: {data_dir}")
        return

    df = extract_all_filings(data_dir, output_file)
    if df is None or df.empty:
        logging.warning("No financial data was extracted.")
        return

    logging.info(f"Extraction complete! Saved {len(df)} records to {output_file.name}")
    print(df.to_string(index=False))


if __name__ == '__main__':
    main()