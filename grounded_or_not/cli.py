"""Command line interface for the claim verification baseline."""

import argparse
import json
from pathlib import Path

from .verifier import verify


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify claims against a reference document")
    parser.add_argument("--reference", required=True, help="Path to reference text")
    parser.add_argument("--claims", required=True, help="Claim text or path to a claims text file")
    args = parser.parse_args()
    reference = Path(args.reference).read_text(encoding="utf-8")
    claim_arg = args.claims
    claim_path = Path(claim_arg)
    if claim_path.is_file():
        claim_arg = claim_path.read_text(encoding="utf-8")
    print(json.dumps([item.to_dict() for item in verify(reference, claim_arg)], indent=2))


if __name__ == "__main__":
    main()
