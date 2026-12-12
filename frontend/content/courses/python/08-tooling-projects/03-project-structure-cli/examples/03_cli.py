"""예제 3: argparse와 typer로 같은 하위 명령을 만듭니다."""

from __future__ import annotations

import argparse
from typing import Annotated

import typer
from typer.testing import CliRunner


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="order-tools", description="주문 도구")
    parser.add_argument("--verbose", action="store_true", help="자세한 로그")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="주문 추가")
    add.add_argument("sku", help="상품 코드")
    add.add_argument("--qty", type=int, default=1, help="수량")
    add.add_argument("--currency", choices=["KRW", "USD"], default="KRW")

    report = sub.add_parser("report", help="매출 리포트")
    report.add_argument("--region", default="all")
    report.add_argument("--format", choices=["json", "csv"], default="json")
    return parser


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    return build_parser().parse_args(argv)


print("argparse:")
first = parse_args(["add", "HB-1", "--qty", "3", "--currency", "USD"])
second = parse_args(["report", "--region", "서울"])
print(" ", vars(first))
print(" ", vars(second))

app = typer.Typer(help="주문 도구", no_args_is_help=True)


@app.command()
def add(
    sku: Annotated[str, typer.Argument(help="상품 코드")],
    qty: Annotated[int, typer.Option("--qty", min=1)] = 1,
    currency: Annotated[str, typer.Option(help="통화")] = "KRW",
) -> None:
    """주문을 추가합니다."""
    typer.echo(f"추가: {sku} x {qty} ({currency})")


@app.command()
def report(region: str = "all") -> None:
    """매출 리포트를 출력합니다."""
    typer.echo(f"리포트: region={region}")


print("\ntyper:")
runner = CliRunner()
for argv in (["add", "HB-2", "--qty", "2"], ["report", "--region", "부산"]):
    result = runner.invoke(app, argv)
    print(f"  exit={result.exit_code} output={result.stdout.strip()}")
