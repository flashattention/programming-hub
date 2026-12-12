"""과제: SLO 오류 예산과 다중 창 경보를 계산하세요.

온콜 당번이 "지금 페이지를 보내야 하나?"를 판단할 수 있도록 네 함수를 완성합니다.

1) parse_slo(text)
   - "99.9%" -> 0.999, "0.995" -> 0.995
   - 0보다 크고 1보다 작은 값만 허용하고, 그 밖의 값·형식은 ValueError

2) burn_rate(slo, errors, total)
   - 관측 오류율 / (1 - slo)
   - total 이 0 이하면 0.0

3) budget_remaining(slo, errors, total)
   - 1 - (errors / 허용오류수), 허용오류수 = total * (1 - slo)
   - 예산을 다 쓰면 0, 초과하면 음수
   - 허용오류수가 0 이하면 0.0

4) alert_level(burn_1h, burn_6h)
   - burn_1h >= 14.4 이고 burn_6h >= 6 이면 "page"
   - 그렇지 않고 burn_6h >= 1 이면 "ticket"
   - 그 밖에는 "ok"

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations


def parse_slo(text: str) -> float:
    # TODO: % 를 처리하고 범위를 검증하세요.
    raise NotImplementedError("parse_slo 를 구현하세요")


def burn_rate(slo: float, errors: int, total: int) -> float:
    # TODO
    raise NotImplementedError("burn_rate 를 구현하세요")


def budget_remaining(slo: float, errors: int, total: int) -> float:
    # TODO
    raise NotImplementedError("budget_remaining 를 구현하세요")


def alert_level(burn_1h: float, burn_6h: float) -> str:
    # TODO: 짧은 창과 긴 창을 함께 보세요.
    raise NotImplementedError("alert_level 를 구현하세요")


if __name__ == "__main__":
    try:
        assert abs(parse_slo("99.9%") - 0.999) < 1e-12, "'99.9%' 는 0.999 입니다"
        assert abs(parse_slo("0.995") - 0.995) < 1e-12, "'0.995' 는 그대로 0.995 입니다"
        assert abs(parse_slo("99.99%") - 0.9999) < 1e-12, "'99.99%' 는 0.9999 입니다"
        for bad in ["100%", "0%", "abc", "1.2"]:
            try:
                parse_slo(bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"'{bad}' 는 잘못된 SLO 이므로 ValueError 여야 합니다")

        assert abs(burn_rate(0.999, 3, 1000) - 3.0) < 1e-9, "오류율 0.3% / 허용 0.1% = 번 레이트 3"
        assert burn_rate(0.999, 0, 1000) == 0.0, "오류가 없으면 번 레이트는 0 입니다"
        assert abs(burn_rate(0.99, 10, 1000) - 1.0) < 1e-9, "허용과 같은 오류율이면 번 레이트는 1 입니다"
        assert burn_rate(0.999, 5, 0) == 0.0, "요청이 0건이면 0.0 입니다"

        assert abs(budget_remaining(0.999, 50, 100_000) - 0.5) < 1e-9, "허용 100건 중 50건 사용 → 50% 남음"
        assert abs(budget_remaining(0.999, 150, 100_000) + 0.5) < 1e-9, "허용의 1.5배를 쓰면 -50% 입니다"
        assert budget_remaining(0.999, 0, 100_000) == 1.0, "오류가 없으면 예산은 100% 남습니다"
        assert budget_remaining(0.999, 1, 0) == 0.0, "요청이 0건이면 0.0 입니다"

        assert alert_level(20, 7) == "page", "두 창 모두 높으면 즉시 대응입니다"
        assert alert_level(20, 3) == "ticket", "긴 창이 6 미만이면 티켓입니다"
        assert alert_level(10, 5) == "ticket", "짧은 창이 14.4 미만이면 페이지가 아닙니다"
        assert alert_level(1, 0.5) == "ok", "두 창 모두 낮으면 정상입니다"
        assert alert_level(14.4, 6) == "page", "경계값은 페이지 조건을 만족합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
