#!/usr/bin/env python3
"""admit-sherpa — 个人研究生申请助手 CLI 入口。"""

import sys

from rich.console import Console
from rich.panel import Panel

from src.config import OPENAI_API_KEY
from src.ui.cli import CLI

console = Console()


def main() -> None:
    if not OPENAI_API_KEY:
        console.print(
            Panel(
                "[red]未检测到 OPENAI_API_KEY[/red]\n\n"
                "请在 .env 文件中设置你的 OpenAI API Key：\n"
                "  OPENAI_API_KEY=sk-your-key-here\n\n"
                "参考 .env.example 获取完整配置项。",
                title="配置错误",
                border_style="red",
            )
        )
        sys.exit(1)

    cli = CLI()

    # 单次问答模式
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        cli.run_single(query)
    else:
        cli.run_repl()


if __name__ == "__main__":
    main()
