#!/usr/bin/env python3
"""TikTok Shop 跨境店定价计算器（标准库，零依赖）。

公式：
    售价 = (采购成本 + 国内运费 + 国际物流成本)
           ÷ (1 − 平台佣金率 − 交易手续费率 − 达人佣金率 − 收款费率 − 退货损耗率 − 目标净利率)

用法示例：
    python scripts/pricing.py --market US --cost 30 --domestic-ship 5 --intl-ship 40 \
        --creator-rate 0.10 --target-profit 0.20

费率预设见 config/markets.json；实际费率以卖家中心对应类目为准，可用 --commission / --transaction 覆盖。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parent.parent
MARKETS_FILE = ROOT / "config" / "markets.json"


def load_markets(path: Path | None = None) -> Dict:
    with open(path or MARKETS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def compute_price(
    cost: float,
    domestic_ship: float,
    intl_ship: float,
    commission: float,
    transaction: float,
    creator: float,
    other: float,
    return_loss: float,
    target_profit: float,
) -> Dict:
    """按费用结构倒推售价，并返回费用拆解。所有金额单位为人民币元。"""
    fixed_cost = cost + domestic_ship + intl_ship
    if fixed_cost <= 0:
        raise ValueError("固定成本必须大于 0")
    rates = {
        "平台佣金": commission,
        "交易手续费": transaction,
        "达人佣金": creator,
        "收款服务费": other,
        "退货损耗": return_loss,
        "目标净利": target_profit,
    }
    for name, r in rates.items():
        if r < 0 or r >= 1:
            raise ValueError(f"{name}费率必须在 [0, 1) 内，当前为 {r}")
    total_rate = sum(rates.values())
    denominator = 1 - total_rate
    if denominator <= 0:
        raise ValueError(f"费率合计 {total_rate:.2%} ≥ 100%，无法定价，请检查费率设置")

    price = fixed_cost / denominator
    breakdown = {name: round(price * r, 2) for name, r in rates.items()}
    return {
        "price_cny": round(price, 2),
        "fixed_cost_cny": round(fixed_cost, 2),
        "cost_cny": round(cost, 2),
        "domestic_ship_cny": round(domestic_ship, 2),
        "intl_ship_cny": round(intl_ship, 2),
        "rates": rates,
        "total_rate": round(total_rate, 6),
        "breakdown_cny": breakdown,
        "net_profit_cny": breakdown["目标净利"],
        "margin_verified": round(price * target_profit, 2) == breakdown["目标净利"],
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="TikTok Shop 跨境店定价计算器")
    p.add_argument("--market", required=True, help="市场代码，如 US / UK / EU / PH / SG / MY / TH / VN")
    p.add_argument("--cost", type=float, required=True, help="1688 采购成本（元）")
    p.add_argument("--domestic-ship", type=float, default=None, help="国内段运费（元），默认取 config 的 5")
    p.add_argument("--intl-ship", type=float, default=0.0, help="国际段物流成本（头程+尾程，元）")
    p.add_argument("--creator-rate", type=float, default=None, help="达人佣金率，如 0.10")
    p.add_argument("--target-profit", type=float, default=None, help="目标净利率，如 0.20")
    p.add_argument("--return-loss", type=float, default=None, help="退货损耗率，默认 0.02")
    p.add_argument("--other-rate", type=float, default=None, help="收款/支付服务费率，默认 0.005")
    p.add_argument("--commission", type=float, default=None, help="覆盖市场预设的平台佣金率")
    p.add_argument("--transaction", type=float, default=None, help="覆盖市场预设的交易手续费率")
    p.add_argument("--fx", type=float, default=None, help="汇率（1 本地币 = ? 人民币），填了才输出本地币种售价")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    cfg = load_markets()
    market = args.market.upper()
    if market not in cfg["markets"]:
        print(f"未知市场 {market}，可选：{', '.join(cfg['markets'])}", file=sys.stderr)
        return 2
    m = cfg["markets"][market]
    d = cfg["defaults"]

    commission = m["commission_rate"] if args.commission is None else args.commission
    transaction = m["transaction_rate"] if args.transaction is None else args.transaction
    domestic_ship = d["domestic_ship_cny"] if args.domestic_ship is None else args.domestic_ship
    creator = d["creator_rate"] if args.creator_rate is None else args.creator_rate
    other = d["other_rate"] if args.other_rate is None else args.other_rate
    return_loss = d["return_loss_rate"] if args.return_loss is None else args.return_loss
    target_profit = d["target_profit_rate"] if args.target_profit is None else args.target_profit

    try:
        result = compute_price(
            cost=args.cost,
            domestic_ship=domestic_ship,
            intl_ship=args.intl_ship,
            commission=commission,
            transaction=transaction,
            creator=creator,
            other=other,
            return_loss=return_loss,
            target_profit=target_profit,
        )
    except ValueError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2

    out = {
        "market": market,
        "market_name": m["name"],
        "currency": m["currency"],
        "price_cny": result["price_cny"],
    }
    if args.fx:
        out["price_local"] = round(result["price_cny"] / args.fx, 2)

    if args.json:
        print(json.dumps({**out, **result}, ensure_ascii=False, indent=2))
        return 0

    print(f"【TikTok Shop 定价】{market}（{m['name']}）")
    print(f"  采购成本 {args.cost:.2f} + 国内运费 {domestic_ship:.2f} + 国际物流 {args.intl_ship:.2f} = 固定成本 {result['fixed_cost_cny']:.2f} 元")
    print("  费率：")
    for name, r in result["rates"].items():
        print(f"    {name} {r:.2%}  →  {result['breakdown_cny'][name]:.2f} 元")
    print(f"  ── 费率合计 {result['total_rate']:.2%}")
    print(f"  ✅ 建议零售价（本地展示价）：{result['price_cny']:.2f} 元", end="")
    if args.fx:
        print(f" ≈ {out['price_local']:.2f} {m['currency']}（按汇率 {args.fx}）")
    else:
        print()
    if args.commission is None:
        print(f"  注：佣金按 {market} 预设 {m['commission_rate']:.2%}（{m['commission_note']}）")
    if args.transaction is None and m["transaction_rate"]:
        print(f"  注：交易手续费 {m['transaction_rate']:.2%}（{m['transaction_note']}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())