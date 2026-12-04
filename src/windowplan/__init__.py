"""Deterministic work-block planning around fixed commitments."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from graphlib import CycleError, TopologicalSorter


def _utc(value: datetime) -> datetime:
    if value.utcoffset() is None:
        raise ValueError("Timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _minutes(value: int, *, minimum: int = 0) -> timedelta:
    if type(value) is not int or not minimum <= value <= 525_600:
        raise ValueError(f"Minutes must be an integer in [{minimum}, 525600]")
    return timedelta(minutes=value)


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "start", _utc(self.start))
        object.__setattr__(self, "end", _utc(self.end))
        if self.start >= self.end:
            raise ValueError("A window must have positive duration")


@dataclass(frozen=True)
class Task:
    id: str
    minutes: int
    deadline: datetime | None = None
    priority: int = 0
    dependencies: tuple[str, ...] = ()


@dataclass(frozen=True)
class Block:
    task_id: str
    window: Window


@dataclass(frozen=True)
class Remainder:
    task_id: str
    minutes: int
    reason: str


@dataclass(frozen=True)
class Plan:
    blocks: tuple[Block, ...]
    remaining: tuple[Remainder, ...]


def _free_windows(horizon, busy, buffer):
    cursor = horizon.start
    free = []
    for window in sorted(busy, key=lambda item: item.start):
        start = max(window.start, horizon.start) - min(buffer, max(window.start - horizon.start, timedelta()))
        end = min(window.end, horizon.end) + min(buffer, max(horizon.end - window.end, timedelta()))
        if end <= cursor or start >= horizon.end:
            continue
        if start > cursor:
            free.append([cursor, start])
        cursor = end
    if cursor < horizon.end:
        free.append([cursor, horizon.end])
    return free


def plan(horizon: Window, busy, tasks, *, buffer_minutes: int = 0,
         break_minutes: int = 0, max_block_minutes: int = 90) -> Plan:
    """Allocate whole minutes with earlier ready deadlines taking precedence."""
    buffer = _minutes(buffer_minutes)
    rest = _minutes(break_minutes)
    max_block = _minutes(max_block_minutes, minimum=1)
    by_id = {}
    deadlines = {}
    for task in tasks:
        if not isinstance(task.id, str) or not task.id or task.id in by_id:
            raise ValueError("Task IDs must be nonempty and unique")
        _minutes(task.minutes, minimum=1)
        if type(task.priority) is not int:
            raise ValueError("Priority must be an integer")
        by_id[task.id] = task
        deadlines[task.id] = _utc(task.deadline) if task.deadline is not None else horizon.end

    graph = TopologicalSorter()
    for task in by_id.values():
        if set(task.dependencies) - by_id.keys():
            raise ValueError(f"Unknown prerequisite for {task.id!r}")
        graph.add(task.id, *task.dependencies)
    try:
        graph.prepare()
    except CycleError:
        raise ValueError("Task dependencies contain a cycle") from None

    free = _free_windows(horizon, busy, buffer)
    blocks, remaining = [], []
    finished = {}
    ready = list(graph.get_ready())
    while ready:
        task_id = min(ready, key=lambda key: (deadlines[key], by_id[key].priority, key))
        ready.remove(task_id)
        task = by_id[task_id]
        left = task.minutes
        if all(parent in finished for parent in task.dependencies):
            earliest = max((finished[parent] for parent in task.dependencies), default=horizon.start)
            for slot in free:
                start = max(slot[0], earliest)
                end = min(slot[1], deadlines[task_id])
                while left and end - start >= timedelta(minutes=1):
                    duration = min(end - start, max_block, timedelta(minutes=left))
                    minutes = duration // timedelta(minutes=1)
                    stop = start + timedelta(minutes=minutes)
                    blocks.append(Block(task_id, Window(start, stop)))
                    left -= minutes
                    start = stop + min(rest, horizon.end - stop)
                    slot[0] = start
                if not left:
                    finished[task_id] = stop
                    break
            if left:
                remaining.append(Remainder(task_id, left, "insufficient_time"))
        else:
            remaining.append(Remainder(task_id, left, "prerequisite_unscheduled"))
        graph.done(task_id)
        ready.extend(graph.get_ready())

    return Plan(tuple(sorted(blocks, key=lambda block: block.window.start)), tuple(remaining))
