# Windowplan

Windowplan is a Python library for proposing work blocks around fixed commitments.
Give it a planning window, busy intervals, and tasks with optional deadlines and
prerequisites. It returns scheduled blocks and explains which work remains.

The scheduler has no runtime dependencies, network access, calendar credentials,
or persistence. It evolved from the deterministic planning logic in JARVIS.

## Install from the checkout

Python 3.10 or later is required.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install .
python examples/workday.py
```

## Example

```python
from datetime import datetime
from windowplan import Task, Window, plan

def at(hour):
    return datetime.fromisoformat(f"2026-01-12T{hour}:00+00:00")

proposal = plan(
    Window(at("09:00"), at("12:00")),
    [Window(at("10:00"), at("10:30"))],
    [
        Task("draft", 45),
        Task("review", 30, deadline=at("12:00"), dependencies=("draft",)),
    ],
    buffer_minutes=5,
    break_minutes=5,
)
for block in proposal.blocks:
    print(block.task_id, block.window.start.isoformat(), block.window.end.isoformat())
```

Drafting starts at 09:00 UTC. Review is split across the meeting.
See [architecture and scheduling rules](docs/architecture.md) for dependency,
deadline, and break semantics.

## Run tests

```sh
python -m unittest discover -s tests -v
```

Windowplan is released under the [MIT License](LICENSE).
