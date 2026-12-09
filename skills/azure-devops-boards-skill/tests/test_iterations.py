"""Sprint (iteration) management: list, create with team assignment, and guarded delete."""
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "scripts"))

import azure_devops_boards as module  # noqa: E402

ORG, PROJECT, TEAM = "https://dev.azure.com/o", "P", "T"


def _node(name, start=None, finish=None):
    return {"name": name, "identifier": f"guid-{name}", "path": f"\\{PROJECT}\\Iteration\\{name}",
            "attributes": {"startDate": start, "finishDate": finish} if start else None,
            "children": None}


def _tree(*nodes):
    return {"name": PROJECT, "path": f"\\{PROJECT}\\Iteration", "attributes": None, "children": list(nodes)}


def _flat(name, start, finish):
    return {"path": f"{PROJECT}\\{name}", "nodePath": f"\\{PROJECT}\\Iteration\\{name}", "name": name,
            "identifier": f"guid-{name}", "startDate": start, "finishDate": finish}


ITERATIONS = [
    _flat("Sprint_2026_S03", "2026-11-19T00:00:00Z", "2026-12-02T00:00:00Z"),
    _flat("Sprint_2026_S04", "2026-12-03T00:00:00Z", "2026-12-16T00:00:00Z"),
]
TARGET = _flat("Sprint_2024_S02", "2026-11-05T00:00:00Z", "2026-11-18T00:00:00Z")


def _args(**overrides):
    base = SimpleNamespace(organization=ORG, project=PROJECT, team=TEAM, apply=False,
                           name="Sprint_2026_S04", start_date="2026-12-03", finish_date="2026-12-16",
                           path="P\\Sprint_2024_S02")
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


def _run(func, args):
    with redirect_stdout(io.StringIO()) as buf:
        func(args)
    return json.loads(buf.getvalue())


class ListIterationsTests(unittest.TestCase):
    def test_lists_project_iterations_with_dates(self):
        tree = _tree(_node("Sprint_2026_S03", "2026-11-19T00:00:00Z", "2026-12-02T00:00:00Z"),
                     _node("Iteration 3"))
        with mock.patch.object(module, "_az_boards", return_value=tree) as az:
            out = _run(module.list_iterations, _args())
        self.assertEqual(out, [
            {"path": "P\\Sprint_2026_S03", "nodePath": "\\P\\Iteration\\Sprint_2026_S03", "name": "Sprint_2026_S03",
             "identifier": "guid-Sprint_2026_S03",
             "startDate": "2026-11-19T00:00:00Z", "finishDate": "2026-12-02T00:00:00Z"},
            {"path": "P\\Iteration 3", "nodePath": "\\P\\Iteration\\Iteration 3", "name": "Iteration 3",
             "identifier": "guid-Iteration 3",
             "startDate": None, "finishDate": None},
        ])
        self.assertEqual(az.call_args[0][1:3], ("iteration", "project"))

    def test_rejects_non_tree_payload(self):
        with mock.patch.object(module, "_az_boards", return_value=[]):
            with self.assertRaisesRegex(RuntimeError, "invalid iteration tree"):
                module.list_iterations(_args())


class IterationCreateTests(unittest.TestCase):
    def test_validate_mode_writes_nothing(self):
        with mock.patch.object(module, "_az_boards") as az:
            out = _run(module.iteration_create, _args())
        az.assert_not_called()
        self.assertEqual(out, {"mode": "validated", "path": "P\\Sprint_2026_S04",
                               "startDate": "2026-12-03", "finishDate": "2026-12-16"})

    def test_finish_before_start_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "precedes start"):
            module.iteration_create(_args(start_date="2026-12-16", finish_date="2026-12-03"))

    def test_bad_date_format_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "YYYY-MM-DD"):
            module.iteration_create(_args(start_date="12/03/2026"))

    def test_apply_creates_assigns_and_reads_back(self):
        replies = [
            _tree(),                                                           # existing check
            {},                                                                # project create
            _tree(_node("Sprint_2026_S04", "2026-12-03T00:00:00Z", "2026-12-16T00:00:00Z")),  # read-back
            {},                                                                # team add
            ["P\\Sprint_2026_S03", "P\\Sprint_2026_S04"],                      # team list
        ]
        with mock.patch.object(module, "_az_boards", side_effect=replies):
            out = _run(module.iteration_create, _args(apply=True))
        self.assertEqual(out, {"mode": "applied", "path": "P\\Sprint_2026_S04",
                               "identifier": "guid-Sprint_2026_S04",
                               "startDate": "2026-12-03", "finishDate": "2026-12-16"})

    def test_existing_iteration_with_same_dates_only_assigns(self):
        replies = [
            _tree(_node("Sprint_2026_S04", "2026-12-03T00:00:00Z", "2026-12-16T00:00:00Z")),  # existing
            {},                                                                # team add
            ["P\\Sprint_2026_S04"],                                            # team list
        ]
        with mock.patch.object(module, "_az_boards", side_effect=replies) as az:
            out = _run(module.iteration_create, _args(apply=True))
        self.assertEqual(out["mode"], "applied")
        self.assertEqual(az.call_args_list[1][0][1:5], ("iteration", "team", "add", "--id"))

    def test_existing_iteration_with_other_dates_fails(self):
        replies = [_tree(_node("Sprint_2026_S04", "2026-12-01T00:00:00Z", "2026-12-14T00:00:00Z"))]
        with mock.patch.object(module, "_az_boards", side_effect=replies):
            with self.assertRaisesRegex(RuntimeError, "different dates"):
                module.iteration_create(_args(apply=True))

    def test_missing_team_assignment_fails(self):
        replies = [{}, {}, _tree(_node("Sprint_2026_S04", "2026-12-03T00:00:00Z", "2026-12-16T00:00:00Z")), {}, ["P\\Sprint_2026_S03"]]
        with mock.patch.object(module, "_az_boards", side_effect=replies):
            with self.assertRaisesRegex(RuntimeError, "not assigned"):
                module.iteration_create(_args(apply=True))


class IterationDeleteTests(unittest.TestCase):
    def _client(self, ids):
        client = SimpleNamespace(sprint_item_ids=lambda _: ids)
        return client

    def test_work_items_block_deletion(self):
        with mock.patch.object(module, "connect", return_value=(self._client([1536, 1537]), None)):
            with self.assertRaisesRegex(RuntimeError, "still has work items.*1536"):
                module.iteration_delete(_args())

    def test_project_root_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, "Refusing"):
            module.iteration_delete(_args(path="P"))

    def test_empty_iteration_deletes_and_reads_back(self):
        with mock.patch.object(module, "connect", return_value=(self._client([]), None)), \
                mock.patch.object(module, "_az_boards", return_value={}), \
                mock.patch.object(module, "project_iterations", side_effect=[ITERATIONS + [TARGET], ITERATIONS]):
            out = _run(module.iteration_delete, _args(apply=True))
        self.assertEqual(out, {"mode": "applied", "deleted": "P\\Sprint_2024_S02"})

    def test_missing_iteration_fails(self):
        with mock.patch.object(module, "connect", return_value=(self._client([]), None)), \
                mock.patch.object(module, "project_iterations", return_value=ITERATIONS):
            with self.assertRaisesRegex(RuntimeError, "was not found"):
                module.iteration_delete(_args(apply=True))

    def test_surviving_iteration_fails(self):
        with mock.patch.object(module, "connect", return_value=(self._client([]), None)), \
                mock.patch.object(module, "_az_boards", return_value={}), \
                mock.patch.object(module, "project_iterations", side_effect=[ITERATIONS + [TARGET], ITERATIONS + [TARGET]]):
            with self.assertRaisesRegex(RuntimeError, "still exists"):
                module.iteration_delete(_args(apply=True))


if __name__ == "__main__":
    unittest.main()