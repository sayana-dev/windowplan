"""Schedule a synthetic workday with a fixed meeting."""
from datetime import datetime

from windowplan import Task, Window, plan


def at(hour):
    return datetime.fromisoformat(f"2026-01-12T{hour}:00+00:00")


def main():
    proposal = plan(
        Window(at("09:00"), at("12:00")),
        [Window(at("10:00"), at("10:30"))],
        [Task("draft", 45), Task("review", 30, at("12:00"), dependencies=("draft",))],
        buffer_minutes=5,
        break_minutes=5,
    )
    for block in proposal.blocks:
        print(block.task_id, block.window.start.isoformat(), block.window.end.isoformat())


if __name__ == "__main__":
    main()
