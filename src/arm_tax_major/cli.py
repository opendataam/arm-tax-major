import argparse
import logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-tax-major")
    parser.add_argument("command", choices=("catalog", "fetch", "build", "translate", "translate-local", "enrich-karg", "register", "snapshot", "reference", "docs", "qc"))
    parser.add_argument("--offline", action="store_true", help="catalog: rebuild manifests from the saved pages; translate: refresh the manifest without network requests")
    parser.add_argument("--refresh", action="store_true", help="fetch: request every listed file again and replace those whose content changed under the same URL")
    parser.add_argument("--model-dir", default="data/models/nllb", help="Local CTranslate2 NLLB model directory")
    parser.add_argument("--year", type=int, default=2025, help="register, snapshot, reference: year of the annual ranking that leads the selection of taxpayers")
    parser.add_argument("--top", type=int, default=0, help="register, snapshot, reference: number of taxpayers taken from the top of the selection; 0 takes every ranked taxpayer")
    parser.add_argument("--path", help="snapshot: Parquet snapshot of the State Register of Legal Entities")
    parser.add_argument("--limit", type=int, help="enrich-karg: limit enrichment to the first N taxpayers for a pilot run")
    parser.add_argument("--rate", type=float, default=1.0, help="enrich-karg: maximum requests per second")
    parser.add_argument("--workers", type=int, default=2, help="enrich-karg: concurrent workers")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")

    if args.command == "catalog":
        from .catalog import crawl
        crawl(offline=args.offline)
    elif args.command == "fetch":
        from .fetch import download_all
        download_all(refresh=args.refresh)
    elif args.command == "build":
        from .build import build
        build()
    elif args.command == "translate":
        from .translations import translate
        translate(offline=args.offline)
    elif args.command == "translate-local":
        from .local_translation import translate_local
        translate_local(args.model_dir)
    elif args.command == "enrich-karg":
        from .karg import collect
        collect(limit=args.limit, rate=args.rate, workers=args.workers)
    elif args.command == "register":
        from .licences import fetch_lists
        from .register import fetch_names
        fetch_lists()
        fetch_names(args.year, args.top)
    elif args.command == "snapshot":
        from .register import extract_snapshot
        if not args.path:
            parser.error("snapshot needs --path with the Parquet snapshot of the State Register")
        extract_snapshot(args.path, args.year, args.top)
    elif args.command == "reference":
        from .reference import update
        update(args.year, args.top)
    elif args.command == "docs":
        from .docs import generate
        generate()
    elif args.command == "qc":
        from .build import print_qc
        print_qc()
