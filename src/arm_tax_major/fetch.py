import logging
import zipfile
from pathlib import Path

from . import config
from .http import Client
from .utils import read_json, sha256_bytes, utc_now, write_json

log = logging.getLogger(__name__)


OLE2_SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
REQUIRED_ZIP_MEMBERS = {
    "xlsx": {"xl/workbook.xml", "[Content_Types].xml"},
    "xlsm": {"xl/workbook.xml", "[Content_Types].xml"},
    "docx": {"word/document.xml", "[Content_Types].xml"},
    "zip": set(),
}


def validate_file(path: Path, extension: str) -> None:
    """Reject truncated downloads and HTML error pages saved under a document extension."""
    if extension in REQUIRED_ZIP_MEMBERS:
        if not zipfile.is_zipfile(path):
            raise ValueError(f"{path} is not a ZIP-based {extension.upper()} file")
        with zipfile.ZipFile(path) as archive:
            if not REQUIRED_ZIP_MEMBERS[extension] <= set(archive.namelist()):
                raise ValueError(f"{path} does not have the required {extension.upper()} members")
            bad_member = archive.testzip()
            if bad_member:
                raise ValueError(f"Corrupt ZIP member in {path}: {bad_member}")
    elif extension in {"xls", "doc"}:
        with path.open("rb") as stream:
            signature = stream.read(8)
        if signature != OLE2_SIGNATURE:
            raise ValueError(f"{path} is not a legacy OLE2 {extension.upper()} file")
    elif extension == "pdf":
        raw = path.read_bytes()
        if b"%PDF-" not in raw[:1024]:
            raise ValueError(f"{path} does not start with a PDF header")
        if b"%%EOF" not in raw[-4096:]:
            raise ValueError(f"{path} has no PDF end-of-file marker; the download is probably truncated")
    elif extension == "csv":
        if path.stat().st_size == 0:
            raise ValueError(f"{path} is empty")
    else:
        raise ValueError(f"Unsupported file extension: {extension}")


def local_path(record: dict) -> Path:
    return config.ROOT / record["local_path"]


def download_all(client: Client | None = None, refresh: bool = False) -> list[dict]:
    """Download every catalogued file that is not here yet.

    With refresh, every listed file is requested again and replaced when SRC has put new content
    under the same URL; the previous copy then remains only in the Git history.
    """
    client = client or Client()
    files = read_json(config.CATALOG_DIR / "files.json", [])
    if not files:
        raise RuntimeError("The file catalog is empty; run the catalog command first")
    config.FILES_DIR.mkdir(parents=True, exist_ok=True)
    for index, record in enumerate(files, 1):
        path = local_path(record)
        known = bool(path.exists() and record.get("sha256") and record.get("url"))
        if record.get("is_listed") is False:
            # SRC removed the link, so the stored copy is all there is.
            log.info("[%d/%d] kept delisted %s", index, len(files), path.name)
            continue
        if known and not refresh:
            log.info("[%d/%d] kept %s", index, len(files), path.name)
            continue
        response = client.get(record["url"])
        raw = response.content
        if known and sha256_bytes(raw) == record["sha256"]:
            log.info("[%d/%d] unchanged %s", index, len(files), path.name)
            continue
        temporary = path.with_suffix(path.suffix + ".part")
        temporary.write_bytes(raw)
        try:
            validate_file(temporary, record["ext"])
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        temporary.replace(path)
        if known:
            log.warning("[%d/%d] %s changed at the source under the same URL; the stored copy was replaced",
                        index, len(files), path.name)
        record.update(size_bytes=len(raw), sha256=sha256_bytes(raw), downloaded_at=utc_now())
        write_json(config.CATALOG_DIR / "files.json", files)
        log.info("[%d/%d] downloaded %s (%d bytes)", index, len(files), path.name, len(raw))
    return files
