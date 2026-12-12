"""예제 2: 임시 패키지를 만들어 import·재노출 확인"""

import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    pkg = root / "shop"
    pkg.mkdir()
    (pkg / "__init__.py").write_text(
        "from .orders import create_order\n__all__ = ['create_order']\n",
        encoding="utf-8",
    )
    (pkg / "orders.py").write_text(
        "def create_order(order_id: str) -> str:\n"
        "    return f'order:{order_id}'\n",
        encoding="utf-8",
    )

    sys.path.insert(0, str(root))
    try:
        import shop
        from shop import create_order
        from shop.orders import create_order as direct

        print("package file:", shop.__file__)
        print("all:", shop.__all__)
        print(create_order("HB-1"))
        print("same function:", create_order is direct)
    finally:
        sys.path.remove(str(root))
        for name in list(sys.modules):
            if name == "shop" or name.startswith("shop."):
                del sys.modules[name]
