"""예제 3: 컨테이너 프로토콜과 연산자 오버로딩"""

from functools import total_ordering


@total_ordering
class Version:
    def __init__(self, parts: tuple[int, ...]):
        self.parts = parts

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.parts == other.parts

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.parts < other.parts

    def __hash__(self) -> int:
        return hash(self.parts)

    def __repr__(self) -> str:
        return "Version(" + ".".join(map(str, self.parts)) + ")"


class ReleaseNotes:
    def __init__(self, entries: dict[Version, str]):
        self._entries = entries

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries)

    def __getitem__(self, key):
        return self._entries[key]

    def __contains__(self, key: object) -> bool:
        return key in self._entries

    def latest(self) -> Version:
        return max(self._entries)


notes = ReleaseNotes({
    Version((1, 9)): "초기 버전",
    Version((1, 10)): "버그 수정",
    Version((2, 0)): "API 개편",
})

print("개수:", len(notes))
print("최신:", notes.latest())
print("2.0 포함:", Version((2, 0)) in notes)
print("1.9 < 2.0:", Version((1, 9)) < Version((2, 0)))
for version in notes:
    print(version, "→", notes[version])
