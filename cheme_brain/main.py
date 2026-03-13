#!/usr/bin/env python3
"""ChemE Brain — CLI entry point."""
import sys
from cheme_brain.orchestrator import orchestrate


def main():
    if len(sys.argv) < 2:
        print('Usage: python -m cheme_brain.main "design a shell-and-tube lean/rich amine heat exchanger"')
        sys.exit(1)

    request = " ".join(sys.argv[1:])
    report = orchestrate(request)
    print(report)


if __name__ == "__main__":
    main()
