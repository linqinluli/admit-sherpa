"""CLI 渲染 — 使用 rich 美化输出。"""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.text import Text

from src.agent import Agent
from src.config import OPENAI_MODEL
from src.sources import RELIABILITY_LABEL

console = Console()


class CLI:
    """交互式 CLI 界面。"""

    def __init__(self) -> None:
        self.agent = Agent()

    def run_repl(self) -> None:
        """运行交互式 REPL。"""
        self._print_banner()

        while True:
            try:
                user_input = Prompt.ask(
                    "[bold cyan]你[/bold cyan]"
                ).strip()
            except (EOFError, KeyboardInterrupt):
                console.print("\n[dim]再见！[/dim]")
                break

            if not user_input:
                continue

            # 指令处理
            if user_input.startswith("/"):
                if self._handle_command(user_input):
                    break
                continue

            self._process_query(user_input)

    def run_single(self, query: str) -> None:
        """单次问答模式。"""
        self._print_banner()
        self._process_query(query)

    def _process_query(self, query: str) -> None:
        """处理单次查询。"""
        try:
            response = self.agent.chat(
                query,
                on_tool_call=self._on_tool_call,
            )
            self._render_response(response)
        except Exception as e:
            console.print(
                Panel(
                    f"[red]处理出错: {type(e).__name__}: {e}[/red]",
                    title="错误",
                    border_style="red",
                )
            )

    def _on_tool_call(self, tool_name: str, args: Dict[str, Any]) -> None:
        """工具调用时的回调 — 显示工具调用面板。"""
        arg_str = ", ".join(f"{k}={v}" for k, v in args.items() if v)
        console.print(
            Panel(
                f"[yellow]{arg_str}[/yellow]" if arg_str else "[dim](无参数)[/dim]",
                title=f"🔧 调用工具: {tool_name}",
                border_style="blue",
                expand=False,
            )
        )

    def _render_response(self, response: str) -> None:
        """渲染 Agent 回复。"""
        # 将 [^ID] 标记转换为上标样式
        formatted = response
        console.print()
        console.print(Markdown(formatted))
        console.print()

    def _handle_command(self, command: str) -> bool:
        """处理斜杠指令，返回是否应退出。"""
        cmd = command.lower().strip()

        if cmd in ("/exit", "/quit", "/q"):
            console.print("[dim]再见！[/dim]")
            return True
        elif cmd == "/reset":
            self.agent.reset()
            console.print("[green]✓ 对话已重置[/green]")
        elif cmd == "/sources":
            self._show_sources()
        elif cmd == "/help":
            self._show_help()
        else:
            console.print(f"[red]未知指令: {command}[/red]")
            console.print("[dim]可用指令: /exit /reset /sources /help[/dim]")
        return False

    def _show_sources(self) -> None:
        """显示当前会话的所有来源。"""
        sources = self.agent.registry.all_sources()
        if not sources:
            console.print("[dim]暂无来源记录[/dim]")
            return

        lines = []
        for s in sources:
            label = RELIABILITY_LABEL.get(s.reliability, "其他")
            lines.append(f"[^{s.id}] {s.title} — {s.url}")
            lines.append(f"  类型: {label} | 访问: {s.accessed_at}")
        console.print(
            Panel(
                "\n".join(lines),
                title=f"参考来源 (共 {len(sources)} 条)",
                border_style="green",
            )
        )

    def _show_help(self) -> None:
        """显示帮助信息。"""
        help_text = """\
可用指令：
  /exit     退出程序
  /reset    清空对话上下文和来源记录
  /sources  查看本次会话的所有参考来源
  /help     显示此帮助信息

使用提示：
  - 直接输入问题即可获得回答
  - Agent 会自动调用工具搜索信息并附带参考来源
  - 选校建议请提供 GPA、TOEFL/GRE、专业方向等背景信息
"""
        console.print(Panel(help_text, title="帮助", border_style="cyan"))

    def _print_banner(self) -> None:
        """打印启动横幅。"""
        banner = f"""\
  ___    ____  ___    ______   ___    ____  __ __
 /'__`\\  /',__\\\\/'_ `\\ /'__`\\ /'___\\  /',__\\\\ \\ \\\\
/\\ \\/\\ `/\\__,`//\\ \\/\\ \\/\\  __//\\__, `\\/\\__,`\\ \\ \\ \\
\\ \\_\\ \\_\\/\\____\\ \\_\\ \\_\\ \\____\\/\\____/\\/\\____/ \\ \\_\\
 \\/_/\\/_/\\/____/\\/_/\\/_/\\/____/\\/___/  \\/___/   \\/_/

 [bold green]个人研究生申请助手[/bold green]
 [dim]模型: {OPENAI_MODEL} | 输入 /help 查看帮助[/dim]
"""
        console.print(banner)
