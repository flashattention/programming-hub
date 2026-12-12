"""예제 1: __init_subclass__로 플러그인 자동 등록"""


class Plugin:
    registry: dict[str, type["Plugin"]] = {}

    def __init_subclass__(cls, *, name: str | None = None, **kwargs):
        super().__init_subclass__(**kwargs)
        key = name or cls.__name__.lower()
        if key in Plugin.registry:
            raise ValueError(f"플러그인 이름 중복: {key}")
        cls.plugin_name = key
        Plugin.registry[key] = cls

    def run(self) -> str:
        raise NotImplementedError


class CsvPlugin(Plugin, name="csv"):
    def run(self) -> str:
        return "csv 처리"


class JsonPlugin(Plugin, name="json"):
    def run(self) -> str:
        return "json 처리"


print(Plugin.registry)
print({k: v().run() for k, v in Plugin.registry.items()})

try:
    class CsvAgain(Plugin, name="csv"):
        pass
except ValueError as e:
    print("중복 거부:", e)
