#!/usr/bin/env python3
"""Command-line entry point for integration.check_appearance."""
import sys

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    from integration.check_appearance import main
    main()
