import argparse
import logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-tax-major")
    parser.add_argument("command", choices=("catalog", "fetch", "build", "translate", "translate-local", "enrich-karg", "docs", "qc"))
    parser.add_argument("--offline", action="store_true", help="Refresh the translation manifest without network requests")
    parser.add_argument("--model-dir", default="data/models/nllb", help="Local CTranslate2 NLLB model directory")
    parser.add_argument("--limit", type=int, help="Limit enrichment to the first N taxpayers for a pilot run")
    parser.add_argument("--rate", type=float, default=1.0, help="Maximum Karg requests per second")
    parser.add_argument("--workers", type=int, default=2, help="Concurrent Karg workers")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")

    if args.command == "catalog":
        from .catalog import crawl
        crawl()
    elif args.command == "fetch":
        from .fetch import download_all
        download_all()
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
    elif args.command == "docs":
        from .docs import generate
        generate()
    elif args.command == "qc":
        from .build import print_qc
        print_qc()
