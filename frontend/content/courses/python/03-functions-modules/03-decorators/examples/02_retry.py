# 인자를 받는 데코레이터: 재시도
import functools


def retry(times=3, exceptions=(ConnectionError,)):
    """일시적 오류(exceptions)가 나면 times 번까지 다시 시도한다."""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as error:
                    print(f"    {func.__name__} {attempt}/{times}회 실패: {error}")
                    if attempt == times:
                        raise  # 마지막 시도: 처리 중인 예외를 그대로 다시 던집니다

        return wrapper

    return decorator


def make_flaky_api(failures):
    """처음 failures 번은 ConnectionError, 그다음부터 성공하는 가짜 결제 API 를 만든다."""
    calls = 0

    def charge(order_id, amount):
        nonlocal calls
        calls += 1
        if calls <= failures:
            raise ConnectionError(f"결제 서버 응답 없음 (호출 {calls})")
        return {"order_id": order_id, "amount": amount, "approved": True}

    return charge


print("== 2번 실패 후 성공 → times=3 이면 통과 ==")
charge = retry(times=3)(make_flaky_api(failures=2))  # @retry(times=3) 과 같은 의미
print("  결과:", charge("A1", 59000))

print()
print("== 5번 실패 → times=3 이면 결국 예외 ==")
charge = retry(times=3)(make_flaky_api(failures=5))
try:
    charge("A2", 4500)
except ConnectionError as error:
    print("  호출한 쪽이 받은 예외:", repr(error))

print()
print("== 재시도 대상이 아닌 오류는 바로 전달 ==")


@retry(times=3)
def validate_card(number):
    if len(number) != 16:
        raise ValueError(f"카드 번호는 16자리여야 합니다: {number!r}")
    return "ok"


try:
    validate_card("1234")
except ValueError as error:
    print("  재시도 없이 바로:", error)

print()
print("== 흔한 실수: 괄호 없이 @retry ==")


@retry  # retry(fetch) 가 호출되어 times 에 함수가 들어갑니다
def fetch(order_id):
    return {"id": order_id}


print("  fetch 의 정체:", fetch.__name__, "← 원래 함수가 아니라 decorator 입니다")
try:
    fetch("A1", "extra")
except TypeError as error:
    print("  TypeError:", error)
print("  인자 하나로 부르면 조용히 엉뚱한 값:", fetch("A1"))
