"""예제 3: field 옵션 — default_factory·compare·order·kw_only"""

from dataclasses import dataclass, field


@dataclass(order=True)
class Job:
    priority: int
    name: str = field(compare=False)
    payload: dict = field(default_factory=dict, repr=False, compare=False)


jobs = [
    Job(5, "email", {"to": "a@example.com"}),
    Job(1, "billing", {"amount": 1000}),
    Job(3, "report"),
]
print("정렬:", sorted(jobs))

print("비교는 priority만:", Job(5, "a") == Job(5, "b"))

try:
    print(Job(1, "x") == 1)
except Exception as e:
    print("비교 오류:", e)


@dataclass(kw_only=True)
class Config:
    host: str
    port: int = 8080


print(Config(host="localhost"))
print(Config(port=9000, host="0.0.0.0"))

try:
    Config("localhost")
except TypeError as e:
    print("위치 인자 거부:", e)

fresh = Job(2, "x")
fresh.payload["retry"] = 1
print("독립 payload:", Job(2, "y").payload)
