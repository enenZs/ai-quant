"""控制台入口：将项目根目录加入 sys.path，避免可编辑安装下工作目录不一致导致无法 import app。"""

from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from app.cli import app as typer_app

    typer_app()


if __name__ == "__main__":
    main()
