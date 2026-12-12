"""예제 3: monkeypatch·tmp_path·mock — pytest로 직접 실행"""

import json
import sys
from unittest.mock import Mock

import pytest


def build_url(path: str) -> str:
    import os
    return os.environ.get("API_BASE", "https://api.example") + path


def atomic_write_json(path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class Notifier:
    def send(self, message: str) -> None:
        raise RuntimeError("실제 호출 금지")


class OrderService:
    def __init__(self, notifier):
        self.notifier = notifier

    def place(self, order_id: str) -> None:
        self.notifier.send(f"주문 {order_id} 접수")


def test_env(monkeypatch):
    monkeypatch.setenv("API_BASE", "https://test.example")
    assert build_url("/orders") == "https://test.example/orders"


def test_tmp_path(tmp_path):
    path = tmp_path / "state.json"
    atomic_write_json(path, {"ok": True, "한글": "값"})
    assert json.loads(path.read_text(encoding="utf-8"))["한글"] == "값"


def test_mock():
    notifier = Mock()
    OrderService(notifier).place("HB-1")
    notifier.send.assert_called_once_with("주문 HB-1 접수")


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
