"""과제 정답: SLO 오류 예산과 다중 창 경보.

실행: python solution.py
"""

from __future__ import annotations


def parse_slo(text: str) -> float:
    raw = text.strip()
    try:
        value = float(raw[:-1]) / 100 if raw.endswith("%") else float(raw)
    except ValueError as exc:
        raise ValueError(f"SLO 형식을 해석할 수 없습니다: {text!r}") from exc
    if not 0 < value < 1:
        raise ValueError(f"SLO 는 0과 1 사이여야 합니다: {text!r}")
    return value


def burn_rate(slo: float, errors: int, total: int) -> float:
    if total <= 0:
        return 0.0
    allowed = 1 - slo
    if allowed <= 0:
        return 0.0
    return (errors / total) / allowed


def budget_remaining(slo: float, errors: int, total: int) -> float:
    allowed_errors = total * (1 - slo)
    if allowed_errors <= 0:
        return 0.0
    return 1 - (errors / allowed_errors)


def alert_level(burn_1h: float, burn_6h: float) -> str:
    if burn_1h >= 14.4 and burn_6h >= 6:
        return "page"
    if burn_6h >= 1:
        return "ticket"
    return "ok"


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
