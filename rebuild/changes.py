"""What differs between the parts list that the user answered earlier and the present one."""

from collections.abc import Iterable
from dataclasses import astuple, dataclass, replace
from enum import StrEnum
from hashlib import sha256

from rebuild.parts import Entry, PartsList


class What(StrEnum):
    """What happened to an entry, in the words of the page."""

    NEW = "new"
    GONE = "no longer on the list"
    LEFT_OUT = "now left out"
    BUILT = "now built"
    CHANGED = "changed"


@dataclass(frozen=True)
class Change:
    """An entry before and now. A new one has nothing before, and one that is gone nothing now."""

    what: What
    before: Entry | None
    now: Entry | None

    @property
    def entry(self) -> Entry:
        found = self.now or self.before
        assert found is not None
        return found

    @property
    def number(self) -> int:
        return self.entry.number

    @property
    def is_only_places(self) -> bool:
        """Whether the list says the same as before, with other measures."""
        if self.before is None or self.now is None:
            return False
        return _words(self.before) == _words(self.now)

    @property
    def is_settled(self) -> bool:
        """Whether it had a question, and nothing but its note changed with the answer."""
        before, now = self.before, self.now
        if before is None or now is None or not before.question or now.question:
            return False
        return _content(replace(before, note=now.note)) == _content(now)


def compare(before: PartsList, now: PartsList) -> list[Change]:
    """New entries, then those that came or went in the building, the others, settled ones."""
    changes = []
    for number in sorted({entry.number for entry in [*before.entries, *now.entries]}):
        old, new = before.find(number), now.find(number)
        if old is None:
            changes.append(Change(What.NEW, None, new))
        elif new is None:
            changes.append(Change(What.GONE, old, None))
        elif old.is_built is not new.is_built:
            changes.append(Change(What.BUILT if new.is_built else What.LEFT_OUT, old, new))
        elif _content(old) != _content(new):
            changes.append(Change(What.CHANGED, old, new))
    return sorted(changes, key=_rank)


def _rank(change: Change) -> int:
    if change.what is What.NEW:
        return 0
    if change.what is not What.CHANGED:
        return 1
    return 3 if change.is_settled else 2


def fingerprint(*entries: Entry) -> str:
    """The version of what the list says about these entries."""
    return digest(repr(_content(entry)) for entry in entries)


def digest(texts: Iterable[str]) -> str:
    return sha256("\n".join(texts).encode()).hexdigest()[:8]


def _words(entry: Entry) -> tuple[str, ...]:
    """What the page says about an entry, but for its places."""
    return (entry.name, str(entry.region), str(entry.action), str(entry.seen), entry.note)


def _content(entry: Entry) -> tuple[object, ...]:
    """Without its question, which has an answer of its own, and its tolerance for the checks."""
    return (entry.number, *_words(entry), [astuple(place) for place in entry.places])
