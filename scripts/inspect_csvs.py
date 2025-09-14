import csv
import itertools
from pathlib import Path


def inspect_csv(path: Path, sample_rows: int = 5) -> None:
    if not path.exists():
        print(f"NOT FOUND: {path}")
        return
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration:
            print(f"EMPTY: {path}")
            return
        print(f"FILE: {path.name}")
        print("COLUMNS:")
        print(header)
        print("SAMPLE:")
        for i, row in enumerate(itertools.islice(reader, sample_rows), 1):
            print(f"Row {i}: {row[:15]}")
        print("-" * 80)


def main():
    for name in ["claim_list_data.csv", "claim_detail_data.csv"]:
        inspect_csv(Path(name))


if __name__ == "__main__":
    main()

