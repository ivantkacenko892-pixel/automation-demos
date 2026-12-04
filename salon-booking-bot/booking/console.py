"""Talk to the bot in the terminal - the safe default: no Telegram, no token, nothing leaves your computer."""

from __future__ import annotations

from datetime import datetime
from typing import Callable, List

from .flow import BookingFlow, Button, Incoming, Reply


def show(replies: List[Reply], output: Callable[[str], None]) -> List[Button]:
    """Print the replies; buttons are numbered so they can be pressed by typing the number."""
    options: List[Button] = []
    for reply in replies:
        lines = reply.text.splitlines() or [""]
        output(f"bot> {lines[0]}")
        for line in lines[1:]:
            output(f"     {line}")
        for row in reply.buttons:
            for button in row:
                options.append(button)
                output(f"       [{len(options)}] {button.label}")
    return options


def run_console(
    flow: BookingFlow,
    now_fn: Callable[[], datetime] = datetime.now,
    input_fn: Callable[[str], str] = input,
    output: Callable[[str], None] = print,
    chat_id: int = 1,
    name: str = "Guest",
) -> None:
    output("Console chat with the bot. Type a number to press a button, /start to begin, q to quit.")
    options = show(flow.handle(Incoming(chat_id, text="/start", name=name), now_fn()), output)
    while True:
        try:
            line = input_fn("you> ").strip()
        except EOFError:
            return
        if line.lower() in {"q", "quit", "exit"}:
            return
        if not line:
            continue
        if line.isdigit() and 1 <= int(line) <= len(options):
            incoming = Incoming(chat_id, data=options[int(line) - 1].data, name=name)
        else:
            incoming = Incoming(chat_id, text=line, name=name)
        options = show(flow.handle(incoming, now_fn()), output)
