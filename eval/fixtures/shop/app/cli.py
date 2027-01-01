import argparse

from .importer import import_orders


def main():
    parser = argparse.ArgumentParser(description="Import orders from a CSV file.")
    parser.add_argument("path", help="CSV file to import")
    parser.add_argument("--dry-run", action="store_true", help="validate without writing")
    args = parser.parse_args()
    import_orders(args.path, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
