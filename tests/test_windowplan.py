from datetime import datetime, timedelta, timezone
import unittest

from windowplan import Task, Window, plan


BASE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def at(minute):
    return BASE + timedelta(minutes=minute)


def window(start, end):
    return Window(at(start), at(end))


class PlanTests(unittest.TestCase):
    def test_nested_and_touching_busy_intervals_stay_occupied(self):
        result = plan(window(0, 60), [window(5, 30), window(10, 12), window(30, 35)],
                      [Task("work", 10)])
        self.assertEqual([b.window for b in result.blocks], [window(0, 5), window(35, 40)])

    def test_buffers_at_horizon_edges(self):
        result = plan(window(0, 60), [window(-10, -2), window(62, 70)],
                      [Task("work", 60)], buffer_minutes=5)
        self.assertEqual(result.blocks[0].window, window(3, 57))
        self.assertEqual(result.remaining[0].minutes, 6)

    def test_break_and_maximum_block(self):
        result = plan(window(0, 60), [], [Task("work", 30)], max_block_minutes=10, break_minutes=5)
        self.assertEqual([b.window for b in result.blocks], [window(0, 10), window(15, 25), window(30, 40)])

    def test_deadline_precedes_priority(self):
        result = plan(window(0, 60), [], [Task("later", 10, priority=-1), Task("now", 10, at(15))])
        self.assertEqual([b.task_id for b in result.blocks], ["now", "later"])

    def test_ready_ties_are_deterministic(self):
        tasks = [Task("b", 10), Task("a", 10)]
        self.assertEqual(plan(window(0, 60), [], tasks), plan(window(0, 60), [], reversed(tasks)))

    def test_dependency_follows_last_block(self):
        tasks = [Task("dependent", 5, at(55), dependencies=("base",)), Task("base", 20)]
        result = plan(window(0, 60), [window(8, 20)], tasks)
        self.assertEqual(result.blocks[-1].window, window(32, 37))

    def test_partial_prerequisite_blocks_dependent(self):
        tasks = [Task("a", 20, at(10)), Task("b", 5, dependencies=("a",))]
        result = plan(window(0, 60), [], tasks)
        self.assertEqual([b.task_id for b in result.blocks], ["a"])
        self.assertEqual([r.reason for r in result.remaining], ["insufficient_time", "prerequisite_unscheduled"])

    def test_rejects_invalid_graphs(self):
        for tasks in ([Task("a", 1, dependencies=("b",))],
                      [Task("a", 1, dependencies=("a",))], [Task("a", 1), Task("a", 1)]):
            with self.subTest(tasks=tasks), self.assertRaises(ValueError):
                plan(window(0, 60), [], tasks)

    def test_rejects_naive_invalid_and_reversed_times(self):
        with self.assertRaises(ValueError):
            window(10, 0)
        with self.assertRaises(ValueError):
            plan(window(0, 60), [], [Task("a", 5, BASE.replace(tzinfo=None))])
        with self.assertRaises(ValueError):
            plan(window(0, 60), [], [Task("a", -5)])

    def test_same_wall_time_with_distinct_offsets(self):
        start = datetime.fromisoformat("2026-11-01T01:30:00-04:00")
        end = datetime.fromisoformat("2026-11-01T01:30:00-05:00")
        self.assertEqual(Window(start, end).end - Window(start, end).start, timedelta(hours=1))
