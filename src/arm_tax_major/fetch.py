import logging
import zipfile
from pathlib import Path

from . import config
from .http import Client
from .utils import read_json, sha256_bytes, utc_now, write_json

log = logging.getLogger(__name__)


def validate_workbook(path: Path, extension: str) -> None:
    if extension in {"xlsx", "xlsm"}:
        if not zipfile.is_zipfile(path):
            raise ValueError(f"{path} is not an XLSX/ZIP file")
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            if "xl/workbook.xml" not in names or "[Content_Types].xml" not in names:
                raise ValueError(f"{path} does not have the required XLSX members")
            bad_member = archive.testzip()
            if bad_member:
                raise ValueError(f"Corrupt ZIP member in {path}: {bad_member}")
    elif extension == "xls":
        with path.open("rb") as stream:
            signature = stream.read(8)
        if signature != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
            raise ValueError(f"{path} is not a legacy OLE2 XLS workbook")
    else:
        raise ValueError(f"Unsupported workbook extension: {extension}")


def local_path(record: dict) -> Path:
    return config.ROOT / record["local_path"]


def download_all(client: Client | None = None) -> list[dict]:
    client = client or Client()
    files = read_json(config.CATALOG_DIR / "files.json", [])
    if not files:
        raise RuntimeError("The file catalog is empty; run the catalog command first")
    config.FILES_DIR.mkdir(parents=True, exist_ok=True)
    for index, record in enumerate(files, 1):
        path = local_path(record)
        if path.exists() and record.get("sha256") and record.get("url"):
            log.info("[%d/%d] kept %s", index, len(files), path.name)
            continue
        response = client.get(record["url"])
        raw = response.content
        temporary = path.with_suffix(path.suffix + ".part")
        temporary.write_bytes(raw)
        try:
            validate_workbook(temporary, record["ext"])
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
        temporary.replace(path)
        record.update(size_bytes=len(raw), sha256=sha256_bytes(raw), downloaded_at=utc_now())
        write_json(config.CATALOG_DIR / "files.json", files)
        log.info("[%d/%d] downloaded %s (%d bytes)", index, len(files), path.name, len(raw))
    return files
