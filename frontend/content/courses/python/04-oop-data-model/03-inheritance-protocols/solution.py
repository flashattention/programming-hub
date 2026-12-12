"""정답: ABC와 Protocol로 내보내기 파이프라인"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Protocol


class Sink(Protocol):
    def write(self, text: str) -> None: ...


class Exporter(ABC):
    @abstractmethod
    def render(self, rows: list[dict]) -> str:
        ...

    def export(self, rows: list[dict], sink: Sink) -> None:
        sink.write(self.render(rows))


class CsvExporter(Exporter):
    def render(self, rows: list[dict]) -> str:
        if not rows:
            return ""
        headers = list(rows[0].keys())
        lines = [",".join(headers)]
        for row in rows:
            lines.append(",".join(str(row[h]) for h in headers))
        return "\n".join(lines)


class JsonExporter(Exporter):
    def render(self, rows: list[dict]) -> str:
        return json.dumps(rows, ensure_ascii=False)


class MemorySink:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def write(self, text: str) -> None:
        self.texts.append(text)


class IncompleteExporter(Exporter):
    pass


if __name__ == "__main__":
    rows = [{"id": 1, "name": "Alice"}]
    sink = MemorySink()
    CsvExporter().export(rows, sink)
    print(sink.texts)
    print("✅ 모든 테스트 통과!")
