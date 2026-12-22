# /// script
# dependencies = ["pygame-ce"]
# ///

import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from src.main import main as game_main  # noqa: E402


async def main() -> None:
    await game_main()


if __name__ == "__main__":
    asyncio.run(main())
