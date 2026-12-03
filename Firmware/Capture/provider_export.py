"""Read a retrieved MicroLab CSV. Write legacy science rows or V6 diagnostic topics to stdout."""
import argparse
from pathlib import Path
import sys

AUXILIARY = {b"V6ctx", b"V6startup", b"V6config", b"V6status", b"V6fault"}


def extract(source, destination, diagnostics=False):
    for row in source:
        fields = row.rstrip(b"\r\n").split(b",", 3)
        auxiliary = (len(fields) == 4 and fields[0].isdigit() and fields[1].isdigit()
                     and fields[2] in AUXILIARY and b"," not in fields[3])
        # Leave malformed or joined records for the existing CRC recovery scanner.
        if auxiliary == diagnostics:
            destination.write(row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args()
    with args.export.open("rb") as source:
        extract(source, sys.stdout.buffer, args.diagnostics)
