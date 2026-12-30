"""Fetch the experiment or verify and import an existing compressed copy."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen

SOURCE = "https://github.com/maks-sh/scikit-uplift-data/releases/download/hillstrom-v1/hillstorm_no_indices.csv.gz"
EXPECTED = "bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f"
TARGET = Path(__file__).resolve().parent / "data" / "hillstrom.csv.gz"


def prepare(source=None, target=TARGET):
    if target.exists():
        payload = target.read_bytes()
    elif source:
        payload = Path(source).read_bytes()
    else:
        print("Downloading the Hillstrom experiment from the scikit-uplift data mirror.")
        with urlopen(SOURCE, timeout=45) as response:
            payload = response.read(5_000_000)
    if hashlib.sha256(payload).hexdigest() != EXPECTED:
        raise ValueError("Dataset checksum mismatch. Check the source before continuing.")
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(payload)
    print("Hillstrom dataset verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", help="Path to an existing hillstrom.csv.gz")
    try:
        prepare(parser.parse_args().source)
    except (ValueError, OSError) as error:
        raise SystemExit(f"{error}\nSee data/README.md for offline setup.")
