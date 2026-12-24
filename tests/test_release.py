"""scripts/release.mjs, run in a small project of its own that has a local origin."""

import os
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "scripts" / "release.mjs"

PYPROJECT = """\
[project]
name = "example"
version = "0.1.0"
requires-python = "==3.13.*"
dependencies = []

[build-system]
requires = ["uv_build>=0.13.10,<0.14"]
build-backend = "uv_build"
"""

NOTES = """
### What is new

It costs $5, says "hello" and `runs` — *everywhere*.

### Known problems

- None that we know of.

"""

OTHER_NOTES = "Fixes a crash.\n"

type State = dict[str, object]


class Project:
    """A project that is ready for its first release, and its origin next to it."""

    def __init__(self, folder: Path) -> None:
        self.root = folder / "project"
        self.origin = folder / "origin.git"
        home = folder / "home"
        home.mkdir(parents=True)
        self.notes = folder / "notes.md"
        self.notes.write_text(NOTES)
        (home / ".gitconfig").write_text("[user]\nname = Somebody\nemail = somebody@example.com\n")

        # Only what is named here gets through. Git hands its hooks a GIT_DIR, and a
        # test that passed it on would commit and tag in this repository.
        passed_on = ("PATH", "UV_PYTHON", "UV_PYTHON_DOWNLOADS")
        self.environment = {name: os.environ[name] for name in passed_on if name in os.environ}
        self.environment |= {
            "HOME": str(home),
            "UV_CACHE_DIR": str(folder / "uv-cache"),
            "UV_OFFLINE": "1",
        }

        self.write("pyproject.toml", PYPROJECT)
        (self.root / "scripts").mkdir()
        shutil.copy(SCRIPT, self.root / "scripts")
        self.run("uv", "lock")
        self.run("git", "init", "--quiet", "--bare", "--initial-branch=main", str(self.origin))
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("remote", "add", "origin", str(self.origin))
        self.archive("2026-01-01-first-change")

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def read(self, name: str) -> str:
        return (self.root / name).read_text()

    def try_to_run(
        self, *command: str, cwd: Path | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            command,
            cwd=cwd or self.root,
            env=self.environment,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=60,
        )

    def run(self, *command: str, cwd: Path | None = None) -> str:
        done = self.try_to_run(*command, cwd=cwd)
        assert done.returncode == 0, f"{command}: {done.stdout}{done.stderr}"
        return done.stdout

    def git(self, *arguments: str) -> str:
        return self.run("git", *arguments).strip()

    def commit(self) -> None:
        """Commit everything and bring it to origin."""
        self.git("add", "--all")
        self.git("commit", "--quiet", "--message=Work")
        self.git("push", "--quiet", "origin", "main")

    def archive(self, change: str) -> None:
        self.write(f"openspec/changes/archive/{change}/proposal.md", "# Proposal\n")
        self.commit()

    def try_release(self, *options: str) -> subprocess.CompletedProcess[str]:
        return self.try_to_run("node", "scripts/release.mjs", *options)

    def release(self, *options: str) -> str:
        """Run the script with the notes and return what it printed."""
        done = self.try_release(f"--notes-file={self.notes}", *options)
        assert done.returncode == 0, done.stdout + done.stderr
        return done.stdout

    def publish(self, printed: str) -> None:
        """Run the push command that the script printed."""
        for command in commands_below(printed, "To publish it"):
            self.run("sh", "-c", command)

    def released(self) -> None:
        """Make 0.1.0 and publish it."""
        self.publish(self.release())

    def refuse_commits(self) -> Path:
        hook = self.root / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho 'the hook says no'\nexit 1\n")
        hook.chmod(0o755)
        return hook

    def on_origin(self) -> str:
        return self.run("git", "for-each-ref", cwd=self.origin)

    def state(self) -> State:
        """Everything a release could change."""
        files = {
            str(path.relative_to(self.root)): path.read_bytes()
            for path in self.root.rglob("*")
            if path.is_file() and ".git" not in path.relative_to(self.root).parts
        }
        return {
            "files": files,
            "commit": self.git("rev-parse", "HEAD"),
            "branch": self.git("rev-parse", "--abbrev-ref", "HEAD"),
            "refs": self.git("for-each-ref"),
            "changed": self.git("status", "--porcelain"),
            "origin": self.on_origin(),
        }

    def refuses(self, *options: str) -> str:
        """Check that the script stops without a change, and return why it did."""
        before = self.state()
        done = self.try_release(*options)
        assert done.returncode != 0, done.stdout
        assert self.state() == before
        return done.stderr


def commands_below(printed: str, heading: str) -> list[str]:
    """The indented lines below the line that starts with this heading."""
    lines = iter(printed.splitlines())
    assert any(line.startswith(heading) for line in lines), printed
    commands = []
    for line in lines:
        if not line.startswith("  "):
            break
        commands.append(line.strip())
    assert commands, printed
    return commands


def section(version: str, day: date, notes: str) -> str:
    return f"## {version} ({day.isoformat()})\n\n{notes.strip()}\n"


@pytest.fixture
def project(tmp_path: Path) -> Project:
    return Project(tmp_path)


# The script asks nothing


@pytest.mark.parametrize("given", [[], ["--dry-run", "--bump=minor"]])
def test_a_missing_option_is_named_not_asked_for(project: Project, given: list[str]) -> None:
    assert "needs --notes-file" in project.refuses(*given)


@pytest.mark.parametrize("option", ["--no-push", "--summary=Text", "--summary-file=notes.md"])
def test_the_options_of_the_old_prompts_are_gone(project: Project, option: str) -> None:
    done = project.try_release(option)

    assert done.returncode == 2
    assert f'Unknown flag "{option}"' in done.stderr


# A prepared release is not pushed


def test_a_prepared_release_is_local_until_the_printed_command_pushes_it(project: Project) -> None:
    before = project.on_origin()

    printed = project.release()

    assert project.on_origin() == before
    assert project.git("tag") == "v0.1.0"

    project.publish(printed)

    published = project.on_origin()
    assert f"{project.git('rev-parse', 'HEAD')} commit\trefs/heads/main" in published
    assert f"{project.git('rev-parse', 'v0.1.0')} tag\trefs/tags/v0.1.0" in published


def test_a_refused_push_publishes_neither_the_commit_nor_the_tag(
    project: Project, tmp_path: Path
) -> None:
    printed = project.release()
    other = tmp_path / "other"
    project.run("git", "clone", "--quiet", str(project.origin), str(other))
    project.run("git", "commit", "--quiet", "--allow-empty", "--message=Faster", cwd=other)
    project.run("git", "push", "--quiet", "origin", "main", cwd=other)
    before = project.on_origin()

    [push] = commands_below(printed, "To publish it")
    assert project.try_to_run("sh", "-c", push).returncode != 0

    assert project.on_origin() == before


# The version


def test_the_first_release_keeps_the_version(project: Project) -> None:
    pyproject, lock = project.read("pyproject.toml"), project.read("uv.lock")

    project.release()

    assert project.git("tag") == "v0.1.0"
    assert project.read("pyproject.toml") == pyproject
    assert project.read("uv.lock") == lock


def test_the_first_release_takes_no_bump(project: Project) -> None:
    said = project.refuses(f"--notes-file={project.notes}", "--bump=minor")

    assert "first release is the version already there, 0.1.0" in said


@pytest.mark.parametrize(
    ("level", "version"), [("patch", "0.1.1"), ("minor", "0.2.0"), ("major", "1.0.0")]
)
def test_a_later_release_raises_the_version(project: Project, level: str, version: str) -> None:
    project.released()

    project.release(f"--bump={level}")

    assert project.git("describe") == f"v{version}"
    assert project.read("pyproject.toml") == PYPROJECT.replace("0.1.0", version)
    assert f'name = "example"\nversion = "{version}"\n' in project.read("uv.lock")
    project.run("uv", "lock", "--check")


def test_a_later_release_needs_a_bump(project: Project) -> None:
    project.released()

    assert "--bump=patch|minor|major" in project.refuses(f"--notes-file={project.notes}")


# What stops a release


@pytest.fixture(params=["dry run", "release"])
def options(request: pytest.FixtureRequest, project: Project) -> list[str]:
    """What stops a release stops its dry run too."""
    dry_run = ["--dry-run"] if request.param == "dry run" else []
    return [f"--notes-file={project.notes}", *dry_run]


def test_a_tag_that_is_only_here_stops_a_release(project: Project, options: list[str]) -> None:
    project.git("tag", "--annotate", "v0.1.0", "--message=Not pushed")

    assert "v0.1.0 is missing on origin" in project.refuses(*options)


def test_a_tag_that_is_only_on_origin_stops_a_release(project: Project, options: list[str]) -> None:
    project.git("tag", "--annotate", "v0.1.0", "--message=Not fetched")
    project.git("push", "--quiet", "origin", "v0.1.0")
    project.git("tag", "--delete", "v0.1.0")

    assert "v0.1.0 is missing here" in project.refuses(*options)


def test_a_tag_that_was_moved_stops_a_release(project: Project, options: list[str]) -> None:
    project.released()
    project.git("tag", "--force", "--annotate", "v0.1.0", "--message=Moved")

    assert "v0.1.0 is not the same here and on origin" in project.refuses(*options)


def test_a_version_changed_by_hand_stops_a_release(project: Project, options: list[str]) -> None:
    project.released()
    project.write("pyproject.toml", PYPROJECT.replace("0.1.0", "0.3.0"))
    project.run("uv", "lock")
    project.commit()

    said = project.refuses(*options, "--bump=minor")

    assert "0.3.0" in said
    assert "v0.1.0" in said


def test_a_lock_file_that_is_behind_stops_a_release(project: Project, options: list[str]) -> None:
    project.write("pyproject.toml", PYPROJECT.replace("0.1.0", "0.3.0"))
    project.commit()

    assert "uv.lock is not up to date" in project.refuses(*options)


def test_an_origin_out_of_reach_stops_a_release(
    project: Project, options: list[str], tmp_path: Path
) -> None:
    project.git("remote", "set-url", "origin", str(tmp_path / "nowhere"))

    assert "Could not read the tags on origin" in project.refuses(*options)


def test_a_changelog_of_another_shape_stops_a_release(project: Project, options: list[str]) -> None:
    project.write("CHANGELOG.md", "# History\n\n# Changelog\n")
    project.commit()

    assert 'CHANGELOG.md does not begin with "# Changelog"' in project.refuses(*options)


def test_notes_that_are_not_there_stop_a_release(project: Project, options: list[str]) -> None:
    project.notes.unlink()

    assert "Could not read the notes" in project.refuses(*options)


def test_empty_notes_stop_a_release(project: Project, options: list[str]) -> None:
    project.notes.write_text(" \n\t\n")

    assert "The notes are empty" in project.refuses(*options)


def test_a_missing_uv_is_explained(project: Project, tmp_path: Path) -> None:
    programs = tmp_path / "programs"
    programs.mkdir()
    for name in ("node", "git", "sh"):
        found = shutil.which(name)
        assert found, name
        (programs / name).symlink_to(found)
    project.environment["PATH"] = str(programs)

    assert "nix develop --command node scripts/release.mjs" in project.refuses("--dry-run")


# The checks of the git state


def test_an_unfinished_change_stops_a_release(project: Project) -> None:
    project.write("openspec/changes/half-done/proposal.md", "# Proposal\n")
    project.commit()

    said = project.refuses("--dry-run")

    assert "In-flight OpenSpec changes" in said
    assert "half-done" in said


def test_a_change_branch_stops_a_release(project: Project) -> None:
    project.git("branch", "change/half-done")

    said = project.refuses("--dry-run")

    assert "change branches detected" in said
    assert "change/half-done" in said


def test_uncommitted_work_stops_a_release(project: Project) -> None:
    project.write("left-over.txt", "")

    said = project.refuses("--dry-run")

    assert "Working tree is not clean" in said
    assert "left-over.txt" in said


def test_another_branch_stops_a_release(project: Project) -> None:
    project.git("switch", "--quiet", "--create", "elsewhere")

    assert "Current branch is `elsewhere`" in project.refuses("--dry-run")


def test_a_main_behind_origin_stops_a_release(project: Project) -> None:
    project.archive("2026-01-02-second-change")
    project.git("reset", "--quiet", "--hard", "HEAD~1")

    assert "is behind `origin/main` by 1 commit" in project.refuses("--dry-run")


# The report


def report(project: Project) -> str:
    before = project.state()
    done = project.try_release("--dry-run")
    assert done.returncode == 0, done.stderr
    assert project.state() == before
    return done.stdout


def test_the_report_before_the_first_release_lists_every_change(project: Project) -> None:
    project.archive("2026-01-02-second-change")

    printed = report(project)

    assert "Version: 0.1.0" in printed
    assert "Newest tag: none" in printed
    assert "2026-01-01-first-change" in printed
    assert "2026-01-02-second-change" in printed


def test_the_report_before_a_second_release_lists_only_later_changes(project: Project) -> None:
    project.released()
    project.archive("2026-01-02-second-change")

    printed = report(project)

    assert "Version: 0.1.0" in printed
    assert "Newest tag: v0.1.0" in printed
    assert "2026-01-01-first-change" not in printed
    assert "2026-01-02-second-change" in printed


def test_the_newest_tag_is_the_highest_version(project: Project) -> None:
    project.write("pyproject.toml", PYPROJECT.replace("0.1.0", "0.10.0"))
    project.run("uv", "lock")
    project.commit()
    for tag in ("v0.10.0", "v0.9.0"):
        project.git("tag", "--annotate", tag, "--message=Released")
    project.git("push", "--quiet", "origin", "--tags")

    assert "Newest tag: v0.10.0" in report(project)


# The commit, the tag and the changelog


def test_the_changelog_of_two_releases(project: Project) -> None:
    first_day = date.today()
    project.released()
    project.notes.write_text(OTHER_NOTES)
    project.release("--bump=minor")
    last_day = date.today()

    assert project.read("CHANGELOG.md") in [
        "# Changelog\n\n"
        + section("0.2.0", later, OTHER_NOTES)
        + "\n"
        + section("0.1.0", earlier, NOTES)
        for earlier in (first_day, last_day)
        for later in (first_day, last_day)
    ]


def test_a_release_is_one_commit_with_an_annotated_tag(project: Project) -> None:
    project.released()
    project.archive("2026-01-02-second-change")
    before = project.git("rev-parse", "HEAD")

    project.release("--bump=minor")

    assert project.git("rev-parse", "HEAD~1") == before
    changed = project.git("diff", "--name-only", "HEAD~1", "HEAD").splitlines()
    assert changed == ["CHANGELOG.md", "pyproject.toml", "uv.lock"]
    message = project.git("show", "--no-patch", "--format=%B", "HEAD")
    assert message == "chore(release): v0.2.0\n\nThe notes are in CHANGELOG.md."
    assert project.git("cat-file", "-t", "v0.2.0") == "tag"
    assert project.git("rev-parse", "v0.2.0^{commit}") == project.git("rev-parse", "HEAD")
    assert project.git("status", "--porcelain") == ""

    # The list of changes is for whoever writes the notes, not for their readers.
    assert "second-change" not in project.read("CHANGELOG.md")
    assert "second-change" not in project.git("cat-file", "tag", "v0.2.0")


# The dry run


@pytest.mark.parametrize("bump", [[], ["--bump=minor"]], ids=["first", "later"])
def test_a_dry_run_shows_the_release_and_changes_nothing(project: Project, bump: list[str]) -> None:
    if bump:
        project.released()
    version = "0.2.0" if bump else "0.1.0"
    before = project.state()
    first_day = date.today()

    printed = project.release("--dry-run", *bump)

    assert project.state() == before
    days = (first_day, date.today())
    assert any(section(version, day, NOTES) in printed for day in days)
    commands = [
        "git add CHANGELOG.md pyproject.toml uv.lock",
        f'git commit -m "chore(release): v{version}" -m "The notes are in CHANGELOG.md."',
        f'git tag -a v{version} -m "lidar-to-3d {version}"',
    ]
    if bump:
        commands.insert(0, f"uv version {version} --no-sync")
    assert commands_below(printed, "Commands") == commands

    project.release(*bump)

    days = (first_day, date.today())
    written = project.read("CHANGELOG.md")
    assert any(written.startswith(f"# Changelog\n\n{section(version, day, NOTES)}") for day in days)


# A failed release


def failed_release(project: Project, *bump: str) -> str:
    done = project.try_release(f"--notes-file={project.notes}", *bump)
    assert done.returncode != 0
    return done.stdout + done.stderr


def what_was_released(project: Project) -> list[str]:
    """The release without its hashes and its times."""
    return [
        project.git("show", "--no-patch", "--format=%B", "HEAD"),
        project.git("diff", "--name-only", "HEAD~1", "HEAD"),
        project.git("tag", "--list", "--format=%(refname) %(objecttype) %(contents)"),
        project.git("describe"),
        project.git("status", "--porcelain"),
        project.read("pyproject.toml"),
        project.read("uv.lock"),
        re.sub(r"\(\d{4}-\d\d-\d\d\)", "(day)", project.read("CHANGELOG.md")),
    ]


@pytest.mark.parametrize("bump", [[], ["--bump=minor"]], ids=["first", "later"])
def test_a_failed_release_can_be_finished(tmp_path: Path, bump: list[str]) -> None:
    project, undisturbed = Project(tmp_path / "failed"), Project(tmp_path / "undisturbed")
    if bump:
        project.released()
        undisturbed.released()
    before = project.state()
    hook = project.refuse_commits()

    said = failed_release(project, *bump)

    assert "the hook says no" in said
    assert project.git("rev-parse", "HEAD") == before["commit"]
    assert project.git("for-each-ref") == before["refs"]
    assert commands_below(said, "To undo")

    hook.unlink()
    for command in commands_below(said, "To finish"):
        project.run("sh", "-c", command)
    undisturbed.release(*bump)

    assert what_was_released(project) == what_was_released(undisturbed)


@pytest.mark.parametrize("bump", [[], ["--bump=minor"]], ids=["first", "later"])
@pytest.mark.parametrize("failing", ["git add", "git commit"])
def test_a_failed_release_can_be_undone(project: Project, bump: list[str], failing: str) -> None:
    if bump:
        project.released()
    before = project.state()
    if failing == "git commit":
        obstacle = project.refuse_commits()
    else:
        # As if another git was at work: nothing can be added.
        obstacle = project.root / ".git" / "index.lock"
        obstacle.touch()

    said = failed_release(project, *bump)

    assert commands_below(said, "[release] This command failed")[0].startswith(failing)
    assert project.state() != before

    obstacle.unlink()
    for command in commands_below(said, "To undo"):
        project.run("sh", "-c", command)

    assert project.state() == before
