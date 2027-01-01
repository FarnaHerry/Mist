#!/usr/bin/env python3
"""Command-line entry point for integration.switch."""
import sys

if __name__ == '__main__':
    sys.dont_write_bytecode = True
    from integration.switch import main
    main()
