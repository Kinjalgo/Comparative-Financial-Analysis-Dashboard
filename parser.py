import logging
import email
from email.policy import default
from pathlib import Path
from bs4 import BeautifulSoup

# Configure logging for production-readiness
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def extract_text_from_mhtml(file_path: Path) -> str:
    """
    Reads an MHTML file, extracts the HTML part, parses it with BeautifulSoup, 
    and returns clean, visible text.
    """
    try:
        # 1. Parse the MHTML (multipart) file using the email library
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            msg = email.message_from_file(f, policy=default)
        
        html_content = ""
        # Walk through the multipart archive to find the HTML payload
        for part in msg.walk():
            if part.get_content_type() == 'text/html':
                html_content = part.get_content()
                break
        
        # Fallback: if no HTML part is found, assume it might be raw HTML saved with an .mhtml extension
        if not html_content:
            html_content = file_path.read_text(encoding='utf-8', errors='ignore')

        # 2. Use BeautifulSoup to parse HTML and extract text
        soup = BeautifulSoup(html_content, 'html.parser')

        # Remove non-visible elements like scripts, styles, and meta tags
        for element in soup(["script", "style", "meta", "noscript"]):
            element.extract()

        # Extract text, using a space separator so words aren't squished together
        text = soup.get_text(separator=' ')

        # 3. Clean up extra whitespace (newlines, tabs, duplicate spaces)
        cleaned_text = ' '.join(text.split())
        return cleaned_text

    except Exception as e:
        logging.error(f"Failed to process {file_path.name}: {e}")
        raise

def main():
    # Define directories using pathlib
    base_dir = Path.cwd()
    data_dir = base_dir / 'data'
    processed_dir = base_dir / 'processed'

    # Create the 'processed' directory if it doesn't already exist
    processed_dir.mkdir(parents=True, exist_ok=True)

    # Validate that the data directory exists
    if not data_dir.exists():
        logging.error(f"Data directory not found at {data_dir}. Please create it and add your SEC .mhtml files.")
        return

    # Find all .mhtml files in the data folder
    mhtml_files = list(data_dir.glob('*.mhtml'))
    
    if not mhtml_files:
        logging.warning(f"No .mhtml files found in {data_dir}.")
        return

    logging.info(f"Found {len(mhtml_files)} .mhtml file(s). Starting processing...")

    # Iterate and process each file
    for file_path in mhtml_files:
        logging.info(f"Parsing: {file_path.name}")
        try:
            # Extract and clean text
            extracted_text = extract_text_from_mhtml(file_path)
            
            # 4. Save the extracted text as a .txt file in the processed/ folder
            output_file = processed_dir / f"{file_path.stem}.txt"
            output_file.write_text(extracted_text, encoding='utf-8')
            
            logging.info(f"Successfully saved to: {output_file.name}")
            
        except Exception:
            # The exception is already logged in the extraction function; we continue to the next file
            continue
            
    logging.info("Processing complete.")

if __name__ == "__main__":
    main()
