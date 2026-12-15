import hashlib
import subprocess
import zipfile
from pathlib import Path

from arm_tax_major.karg import validate_database

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RELEASE = DATA / "release"
DATABASE = DATA / "arm_tax_major.duckdb"
COMPRESSED = RELEASE / "arm_tax_major.duckdb.zst"
RAW_ZIP = RELEASE / "arm-tax-major-raw.zip"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def compress_database() -> None:
    subprocess.run(["zstd", "-19", "--long", "-f", str(DATABASE), "-o", str(COMPRESSED)], check=True)
    digest = hashlib.sha256()
    process = subprocess.Popen(["zstd", "-dc", str(COMPRESSED)], stdout=subprocess.PIPE)
    assert process.stdout is not None
    with process.stdout as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    if process.wait() != 0 or digest.hexdigest() != sha256_file(DATABASE):
        raise RuntimeError("Compressed DuckDB failed the decompression checksum")


def package_raw() -> None:
    with zipfile.ZipFile(RAW_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted((DATA / "raw").rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(ROOT).as_posix())
        enrichment = DATA / "catalog" / "karg_companies.json"
        if enrichment.exists():
            archive.write(enrichment, enrichment.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(RAW_ZIP) as archive:
        if archive.testzip():
            raise RuntimeError("Raw source ZIP failed its integrity check")


def main() -> None:
    if not DATABASE.exists():
        raise FileNotFoundError(DATABASE)
    validate_database(DATABASE)
    RELEASE.mkdir(parents=True, exist_ok=True)
    compress_database()
    package_raw()
    assets = [COMPRESSED, RAW_ZIP]
    checksums = "".join(f"{sha256_file(path)}  {path.name}\n" for path in assets)
    (RELEASE / "SHA256SUMS").write_text(checksums, encoding="utf-8")
    for path in assets:
        print(f"{path.relative_to(ROOT)}\t{path.stat().st_size}\t{sha256_file(path)}")
    print(f"Verified {len(list((DATA / 'raw').rglob('*')))} raw paths and the DuckDB decompression checksum")


if __name__ == "__main__":
    main()
