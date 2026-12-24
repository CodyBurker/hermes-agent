"""A shared temp root is never snapshotted; a project inside one still is."""

import tempfile

from agent.checkpoints.manager import CheckpointManager


def test_temp_root_is_skipped_but_a_project_inside_it_is_not(tmp_path, monkeypatch):
    root = tmp_path / "shared-tmp"
    project = root / "project"
    project.mkdir(parents=True)
    (project / "main.py").write_text("v = 1\n")
    monkeypatch.setattr(tempfile, "tempdir", str(root))

    mgr = CheckpointManager(enabled=True)
    assert not mgr.ensure_checkpoint(str(root), "scratch")
    assert mgr.ensure_checkpoint(str(project), "project")
