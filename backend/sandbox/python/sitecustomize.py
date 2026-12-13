"""Programming Hub 샌드박스 공통 초기화.

AI Agent 코스는 LangChain/LangGraph 예제를 실행한다. API 키가 없는 Mock 모드에서는
langchain_openai 의 ChatOpenAI/OpenAIEmbeddings 를 결정적 모의 모델로 바꾼다.
다른 코스가 langchain 을 import 하지 않으면 추가 비용은 거의 없다.
"""

from __future__ import annotations

import builtins
import os

# 네트워크 이그레스 2차 방어선. HUB_SANDBOX=1 인 사용자 코드 프로세스에서만 동작한다.
try:
    import hub_guard

    hub_guard.install()
except Exception:
    pass

_original_import = builtins.__import__
_patched = False


def _install_mock() -> None:
    global _patched
    if _patched:
        return
    _patched = True
    try:
        from hublab.agentlab_mock import install

        install()
    except Exception:
        pass


def _hub_import(name, globals=None, locals=None, fromlist=(), level=0):
    module = _original_import(name, globals, locals, fromlist, level)
    if name == "langchain_openai":
        _install_mock()
    return module


# 실제 키가 주입된 경우(runner proxy)에는 실제 모델을 쓴다.
_mock_mode = os.environ.get("HUB_MOCK") == "1" or not os.environ.get("OPENAI_API_KEY")
if _mock_mode:
    builtins.__import__ = _hub_import
    # LangChain/LangGraph 예제는 importlib 로 모델을 찾기도 하므로 미리 패치한다.
    if os.environ.get("HUB_AGENT") == "1":
        _install_mock()
