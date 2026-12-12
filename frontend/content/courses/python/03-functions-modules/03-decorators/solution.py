# 정답: 운영에 쓰는 데코레이터 세 개 만들기

import functools


def count_calls(func):
    """호출 횟수를 wrapper.calls 에 센다."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        wrapper.calls += 1
        return func(*args, **kwargs)

    wrapper.calls = 0
    return wrapper


def retry(times=3, exceptions=(ConnectionError,)):
    """exceptions 예외가 나면 최대 times 번까지 호출한다."""
    if times < 1:
        raise ValueError(f"times 는 1 이상이어야 합니다: {times}")

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == times:
                        raise  # 마지막 시도의 예외를 그대로 다시 던집니다

        return wrapper

    return decorator


def memoize(func):
    """위치 인자가 같으면 저장해 둔 결과를 돌려준다."""
    cache = {}

    @functools.wraps(func)
    def wrapper(*args):
        if args not in cache:  # 'in' 으로 확인해야 0 이나 None 결과도 캐시됩니다
            cache[args] = func(*args)
        return cache[args]

    wrapper.cache = cache
    return wrapper


@count_calls
def ping():
    """헬스 체크."""
    return "pong"


ping()
ping()
print("ping 호출 횟수:", getattr(ping, "calls", "없음"))

# ---- 자가 채점 (이 아래는 수정하지 마세요)


def make_flaky(failures, error=ConnectionError):
    """처음 failures 번은 error 를 내고 그다음부터 성공하는 가짜 API. 호출 기록은 .log 에."""
    log = []

    def call_api(order_id, *, amount=0):
        """가짜 결제 API."""
        log.append(order_id)
        if len(log) <= failures:
            raise error(f"실패 {len(log)}")
        return {"order_id": order_id, "amount": amount}

    call_api.log = log
    return call_api


def raises(exc_type, func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except exc_type:
        return True
    return False


# [A] count_calls
assert getattr(ping, "calls", None) == 2, "A: ping 을 두 번 불렀으니 ping.calls 는 2 여야 합니다"
assert ping.__name__ == "ping" and ping.__doc__ == "헬스 체크.", "A: functools.wraps 로 이름과 docstring 을 보존하세요"
counted = count_calls(lambda a, b=0, *, c=0: a + b + c)
assert getattr(counted, "calls", None) == 0, "A: 아직 호출하지 않았으면 calls 는 0 입니다"
assert counted(1) == 1 and counted(1, 2) == 3 and counted(1, b=2, c=3) == 6, "A: 위치·키워드 인자를 그대로 넘기고 반환값을 돌려줘야 합니다"
assert counted.calls == 3, "A: 세 번 호출했으면 3 입니다"
other = count_calls(lambda: None)
other()
assert other.calls == 1 and counted.calls == 3, "A: 데코레이터를 붙인 함수마다 횟수를 따로 세야 합니다"

# [B] retry
api = make_flaky(2)
wrapped = retry(times=3)(api)
assert wrapped("A1", amount=59000) == {"order_id": "A1", "amount": 59000}, "B: 2번 실패 후 3번째에 성공한 결과를 돌려줘야 합니다 (인자도 그대로 넘기세요)"
assert len(api.log) == 3, f"B: 원래 함수는 정확히 3번 호출되어야 합니다 (실제 {len(api.log)}번)"
assert wrapped.__name__ == "call_api" and wrapped.__doc__ == "가짜 결제 API.", "B: functools.wraps 를 쓰세요"

api = make_flaky(3)
assert raises(ConnectionError, retry(times=3)(api), "A2"), "B: times 번 모두 실패하면 예외를 다시 던져야 합니다 (None 을 돌려주면 안 됩니다)"
assert len(api.log) == 3, f"B: times=3 이면 정확히 3번만 시도합니다 (실제 {len(api.log)}번)"

api = make_flaky(1)
assert raises(ConnectionError, retry(times=1)(api), "A3") and len(api.log) == 1, "B: times=1 이면 재시도 없이 한 번만 호출합니다 (경계값)"

api = make_flaky(0)
assert retry(times=5)(api)("A4") == {"order_id": "A4", "amount": 0} and len(api.log) == 1, "B: 첫 시도에 성공하면 더 부르지 않습니다"

api = make_flaky(1, error=ValueError)
assert raises(ValueError, retry(times=3)(api), "A5") and len(api.log) == 1, "B: exceptions 에 없는 예외(ValueError)는 재시도하지 않고 즉시 전달합니다"

api = make_flaky(2, error=TimeoutError)
assert retry(times=3, exceptions=(ConnectionError, TimeoutError))(api)("A6")["order_id"] == "A6", "B: exceptions 로 넘긴 예외 종류를 재시도해야 합니다"
assert raises(ValueError, retry, times=0), "B: times=0 이면 retry(...) 를 부를 때 ValueError"
assert raises(ValueError, retry, times=-1), "B: times 가 음수이면 ValueError"

# [C] memoize
computed = []


@memoize
def stock_level(sku):
    """재고 조회."""
    computed.append(sku)
    return {"KB-01": 5, "MS-02": 0}.get(sku)


results = [stock_level(s) for s in ["KB-01", "MS-02", "KB-01", "MS-02", "NONE", "NONE"]]
assert results == [5, 0, 5, 0, None, None], f"C: 원래 함수의 결과를 돌려줘야 합니다: {results}"
assert computed == ["KB-01", "MS-02", "NONE"], f"C: 같은 인자는 한 번만 계산해야 합니다 (0 과 None 결과도 캐시). 실제 계산: {computed}"
assert getattr(stock_level, "cache", None) == {("KB-01",): 5, ("MS-02",): 0, ("NONE",): None}, "C: wrapper.cache 에 {args 튜플: 결과} 가 있어야 합니다"
assert stock_level.__name__ == "stock_level" and stock_level.__doc__ == "재고 조회.", "C: functools.wraps 를 쓰세요"

adds = []


@memoize
def fee(total, region):
    adds.append((total, region))
    return 3000 if region == "jeju" else 0


assert [fee(1, "jeju"), fee(1, "seoul"), fee(1, "jeju"), fee(2, "jeju")] == [3000, 0, 3000, 3000], "C: 인자가 여러 개인 함수도 처리해야 합니다"
assert len(adds) == 3, "C: (1, 'jeju') 는 한 번만 계산되어야 합니다"
assert stock_level.cache is not fee.cache, "C: 함수마다 캐시가 따로 있어야 합니다"

# 쌓기: count_calls 가 바깥이면 캐시 적중도 호출로 셉니다
@count_calls
@memoize
def square(n):
    return n * n


[square(3) for _ in range(4)]
assert square.calls == 4 and square.__wrapped__.cache == {(3,): 9}, "쌓기: @count_calls 아래 @memoize 를 쌓으면 4번 호출, 계산은 1번입니다"
print("✅ 모든 테스트 통과!")
