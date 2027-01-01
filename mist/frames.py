"""Compatibility entry point for core/generate.py --target frames."""
if __name__ == '__main__':
    import sys
    from pathlib import Path
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from mist.core.generate import main
    sys.exit(main('frames'))
