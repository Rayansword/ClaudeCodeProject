#!/usr/bin/env python3
"""ChemE Brain — CLI entry point."""
import sys
from cheme_brain.orchestrator import classify_request

_UNKNOWN_MSG = (
    "Equipment type not recognised.\n"
    "Please specify one of: heat exchanger, absorber, stripper, pump, vessel, separator."
)


def main():
    if len(sys.argv) < 2:
        print('Usage: python -m cheme_brain.main "design a shell-and-tube lean/rich amine heat exchanger"')
        sys.exit(1)

    request = " ".join(sys.argv[1:])
    domain_dict = classify_request(request)

    if domain_dict is None:
        print(_UNKNOWN_MSG)
        sys.exit(1)

    print(f"Domain: {domain_dict['domain']} / {domain_dict['equipment']}")
    print(f"Required inputs: {domain_dict['required_inputs']}")
    print(f"Extracted inputs: {domain_dict['user_inputs']}")
    print("\n[Research phase not yet implemented — run full pipeline after Task 12]")


if __name__ == "__main__":
    main()
