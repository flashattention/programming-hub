# 상태를 가진 데코레이터: 캐시, 호출 횟수, 타이머 / 쌓는 순서
import functools
import time

print("== 직접 만든 memoize ==")


def memoize(func):
    cache = {}

    @functools.wraps(func)
    def wrapper(*args):
        if args not in cache:
            cache[args] = func(*args)
        return cache[args]

    wrapper.cache = cache
    return wrapper


calls = []


@memoize
def exchange_rate(currency):
    calls.append(currency)  # 실제로 '느린 API' 가 호출된 기록
    return {"USD": 1450, "JPY": 9.3, "EUR": 1580}[currency]


for currency in ["USD", "JPY", "USD", "USD", "EUR", "JPY"]:
    exchange_rate(currency)
print("  요청 6번, 실제 호출:", calls)
print("  캐시 내용:", exchange_rate.cache)
try:
    memoize(len)([1, 2])
except TypeError as error:
    print("  리스트 인자는 키가 될 수 없음:", error)

print()
print("== functools.lru_cache: 크기 제한과 통계 ==")


@functools.lru_cache(maxsize=2)
def product_name(sku):
    return {"KB-01": "기계식 키보드", "MS-02": "무선 마우스", "MN-03": "모니터"}[sku]


for sku in ["KB-01", "MS-02", "KB-01", "MN-03", "MS-02"]:
    product_name(sku)
print("  ", product_name.cache_info())
print("   MS-02 는 MN-03 이 들어오며 밀려나 다시 계산되었습니다 (maxsize=2)")

print()
print("== 함정: 바뀌는 값을 무기한 캐시하면 ==")
stock = {"KB-01": 5}


@functools.cache
def get_stock(sku):
    return stock[sku]


print("  재고:", get_stock("KB-01"))
stock["KB-01"] = 0  # 다 팔림
print("  다 팔린 뒤 재고:", get_stock("KB-01"), "← 여전히 5 (캐시된 옛 값)")
get_stock.cache_clear()
print("  cache_clear 후:", get_stock("KB-01"))

print()
print("== 타이머와 호출 횟수, 쌓는 순서 ==")


def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:  # 성공하든 예외가 나든 실행됩니다
            elapsed_ms = (time.perf_counter() - start) * 1000
            print(f"    [timer] {func.__name__} {elapsed_ms:.0f}ms")

    return wrapper


def count_calls(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return func(*args, **kwargs)

    wrapper.calls = 0
    return wrapper


def retry(times):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except ConnectionError:
                    if attempt == times:
                        raise

        return wrapper

    return decorator


def make_slow_flaky(failures):
    state = {"n": 0}

    def fetch_stock(sku):
        state["n"] += 1
        time.sleep(0.02)  # 20ms 걸리는 가짜 네트워크 호출
        if state["n"] <= failures:
            raise ConnectionError("timeout")
        return 7

    return fetch_stock


print("  @timer 가 바깥 (재시도 전체 시간을 한 번 기록):")
outer = timer(retry(3)(make_slow_flaky(2)))
outer("KB-01")
print("  @retry 가 바깥 (시도마다 timer 가 기록):")
inner = retry(3)(timer(make_slow_flaky(2)))
inner("KB-01")

counted = count_calls(make_slow_flaky(0))
for _ in range(3):
    counted("KB-01")
print("  count_calls:", counted.__name__, "호출", counted.calls, "번")
