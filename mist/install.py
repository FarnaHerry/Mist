#!/usr/bin/env python3
"""Command-line entry point for integration.install."""
import sys

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    from integration.install import main
    main()
