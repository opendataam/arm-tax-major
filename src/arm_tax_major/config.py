from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
FILES_DIR = RAW_DIR / "files"
CATALOG_DIR = DATA_DIR / "catalog"
TRANSLATIONS_DIR = DATA_DIR / "translations"
REFERENCE_DIR = DATA_DIR / "reference"
SQL_DIR = ROOT / "sql"
DOCS_DIR = ROOT / "docs"
DUCKDB_PATH = DATA_DIR / "arm_tax_major.duckdb"

BASE_URL = "https://www.src.am"
MENU_ID = 120
LANGS = {"hy": "am", "ru": "ru", "en": "en"}
USER_AGENT = "arm-tax-major-collector/0.1 (open data research; python-requests)"
# Third-party registers get a User-Agent that names neither this project nor its maintainers.
NEUTRAL_USER_AGENT = "open-data-collector/0.1 (python-requests)"
HTTP_TIMEOUT = 120
HTTP_RETRIES = 4
HTTP_DELAY = 0.25
