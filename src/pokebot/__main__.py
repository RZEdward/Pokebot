"""Enable `python -m pokebot <cmd>` unified CLI execution."""

from pokebot.os.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
