"""과제: ABC와 Protocol로 내보내기 파이프라인을 완성하세요.

1) Exporter(ABC)
   - render(rows) -> str  (추상 메서드)
   - export(rows, sink) -> None
     · render 결과를 sink.write(text)로 전달
     · 반환값은 없음

2) CsvExporter(Exporter)
   - 첫 줄 "id,name", 이후 "1,Alice" 형식, 줄바꿈 \\n

3) JsonExporter(Exporter)
   - json.dumps(rows, ensure_ascii=False) 결과

4) Sink(Protocol)
   - write(text: str) -> None

5) MemorySink
   - write로 받은 텍스트를 texts 리스트에 저장

실행: python exercise.py
정답: solution.py
"""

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
        # TODO: render 후 sink.write
        raise NotImplementedError("export를 구현하세요")


class CsvExporter(Exporter):
    def render(self, rows: list[dict]) -> str:
        # TODO
        raise NotImplementedError("CsvExporter.render를 구현하세요")


class JsonExporter(Exporter):
    def render(self, rows: list[dict]) -> str:
        # TODO
        raise NotImplementedError("JsonExporter.render를 구현하세요")


class MemorySink:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def write(self, text: str) -> None:
        # TODO
        pass


class IncompleteExporter(Exporter):
    pass


if __name__ == "__main__":
    try:
        rows = [{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}]

        try:
            IncompleteExporter()
        except TypeError:
            pass
        else:
            raise AssertionError("추상 메서드 미구현은 TypeError여야 합니다")

        csv_sink = MemorySink()
        CsvExporter().export(rows, csv_sink)
        assert csv_sink.texts == ["id,name\n1,Alice\n2,Bob"], csv_sink.texts

        json_sink = MemorySink()
        JsonExporter().export(rows, json_sink)
        expected = json.dumps(rows, ensure_ascii=False)
        assert json_sink.texts == [expected], json_sink.texts

        class FakeSink:
            def __init__(self) -> None:
                self.value = None

            def write(self, text: str) -> None:
                self.value = text

        fake = FakeSink()
        JsonExporter().export(rows, fake)
        assert fake.value == expected

        assert [c.__name__ for c in CsvExporter.__mro__][:3] == [
            "CsvExporter",
            "Exporter",
            "ABC",
        ], CsvExporter.__mro__

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
