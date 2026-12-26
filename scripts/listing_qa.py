#!/usr/bin/env python3
"""TikTok Shop 上架前 QA 校验（标准库，零依赖）。

读取商品草稿 JSON（字段样例见 examples/draft-listing.example.json），按 TikTok Shop 跨境店
规则 + 店小秘 TikTok 站点字段限制逐项检查，输出 ✅ / ⚠️ / ❌ 报告。

用法：
    python scripts/listing_qa.py examples/draft-listing.example.json

退出码：0 = 无错误（可有警告）；1 = 有错误，不能保存；2 = 参数/文件错误。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
URL_RE = re.compile(r"(https?://|www\.|\.com\b|\.cn\b)", re.I)
PROMO_TOKENS = ("%", "free shipping", "best seller", "hot sale", "clearance", "discount", " off", "sale")
SPECIAL_CHARS = set("!*$#@~^+=|\\<>{}[]")

# 站点枚举（与 config/markets.json 一致，另加 BR / MX / JP）
SITE_MAX_TITLE = {"BR": 300, "MX": 300}
SITE_MIN_TITLE_1 = {"US", "UK", "DE", "ES", "FR", "IE", "IT", "JP"}
SKU_LIMIT_300 = {"US", "UK", "DE", "ES", "FR", "IE", "IT", "JP", "MX", "BR", "EU"}


def _is_number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate(draft: dict) -> list[dict]:
    """返回检查结果列表，每项 {level: ok|warn|error, item, msg}。"""
    out: list[dict] = []

    def ok(item, msg):
        out.append({"level": "ok", "item": item, "msg": msg})

    def warn(item, msg):
        out.append({"level": "warn", "item": item, "msg": msg})

    def err(item, msg):
        out.append({"level": "error", "item": item, "msg": msg})

    if not isinstance(draft, dict):
        err("草稿", "草稿必须是 JSON 对象")
        return out

    site = str(draft.get("site", "")).upper()
    if not site:
        warn("站点", "未填 site，按通用规则（25–255 字符）校验")

    # ---------- 1. 标题 ----------
    title = draft.get("title")
    if not isinstance(title, str) or not title.strip():
        err("标题", "缺少产品标题")
    else:
        t = title.strip()
        max_len = SITE_MAX_TITLE.get(site, 255)
        min_len = 1 if site in SITE_MIN_TITLE_1 else 25
        if len(t) > max_len:
            err("标题", f"长度 {len(t)} 超过上限 {max_len}")
        elif len(t) < min_len:
            err("标题", f"长度 {len(t)} 低于下限 {min_len}")
        elif len(t) < 25:
            warn("标题", f"长度 {len(t)}，建议 ≥25 字符")
        else:
            ok("标题", f"长度 {len(t)} 合规（{min_len}–{max_len}）")
        if CJK_RE.search(t):
            err("标题", "含中文字符，必须是站点语言")
        low = t.lower()
        if "tiktok" in low:
            err("标题", "不得出现未经授权的 “TikTok” 字样")
        if URL_RE.search(t):
            err("标题", "不得包含网址/站外平台名")
        hits = [tok for tok in PROMO_TOKENS if tok in low]
        if hits:
            warn("标题", "疑似促销词：" + "、".join(h.strip() for h in hits) + "（平台规则禁止促销信息）")
        bad = sorted({c for c in t if c in SPECIAL_CHARS})
        if bad:
            warn("标题", "含特殊符号：" + " ".join(bad))

    # ---------- 2. 类目 ----------
    cat_path = draft.get("category_path")
    if not draft.get("category_is_leaf"):
        err("类目", "未选到叶子类目（category_is_leaf 不为 true）")
    elif not isinstance(cat_path, list) or len(cat_path) < 2:
        err("类目", "category_path 缺失或不足两级")
    elif CJK_RE.search(str(cat_path[-1])) and site in ("US", "UK", "EU", "DE", "ES", "FR", "IE", "IT"):
        warn("类目", "末级类目名含中文，确认页面显示为站点语言")
    else:
        ok("类目", "叶子类目：" + " > ".join(str(c) for c in cat_path[-2:]))

    # ---------- 3. 属性 ----------
    attrs = draft.get("attributes")
    if not isinstance(attrs, dict) or attrs.get("required") is None or attrs.get("filled") is None:
        warn("属性", "未提供 attributes.required / attributes.filled，无法核对必填属性")
    elif attrs["filled"] < attrs["required"]:
        err("属性", f"必填属性未填完：{attrs['filled']}/{attrs['required']}")
    else:
        ok("属性", f"必填属性已填 {attrs['filled']}/{attrs['required']}")

    # ---------- 4. 品牌 ----------
    brand = str(draft.get("brand") or "").strip()
    unbranded = {"", "NONE", "NO BRAND", "UNBRANDED", "无品牌"}
    if brand.upper() not in unbranded and not draft.get("brand_authorized"):
        err("品牌", f"品牌填了 “{brand}” 但 brand_authorized 不为 true，未授权品牌不得填写")
    else:
        ok("品牌", "无品牌 / 已授权")

    # ---------- 5. 图片 ----------
    images = draft.get("images") or []
    if not isinstance(images, list) or not images:
        err("图片", "缺少产品主图")
    elif len(images) > 9:
        err("图片", f"图片 {len(images)} 张 > 9 张上限")
    else:
        ok("图片", f"共 {len(images)} 张（≤9）")

    main_count = 0
    for i, im in enumerate(images, 1):
        if not isinstance(im, dict):
            err("图片", f"第 {i} 张图片格式不对")
            continue
        w, h = im.get("width"), im.get("height")
        if _is_number(w) and _is_number(h) and w > 0 and h > 0:
            mn = min(w, h)
            if mn < 300:
                err("图片", f"第 {i} 张 {w}×{h} < 300×300（低于店小秘最低要求）")
            elif mn < 600:
                warn("图片", f"第 {i} 张 {w}×{h} < 600×600（平台要求 ≥600×600）")
            if abs(w - h) > max(2, 0.02 * max(w, h)):
                err("图片", f"第 {i} 张 {w}×{h} 不是 1:1")
        else:
            warn("图片", f"第 {i} 张未提供宽高")
        size_mb = im.get("size_mb")
        if _is_number(size_mb) and size_mb > 5:
            err("图片", f"第 {i} 张 {size_mb}MB > 5MB")
        if im.get("is_main"):
            main_count += 1
            if im.get("white_background") is False:
                warn("图片", "主图不是纯色/白底（平台推荐纯色主图）")
            ratio = im.get("product_ratio")
            if _is_number(ratio) and ratio < 0.6:
                warn("图片", f"主图商品占比 {ratio:.0%} < 60%")
    if images:
        if main_count == 0:
            err("图片", "没有标记 is_main 的主图")
        elif main_count > 1:
            err("图片", f"有 {main_count} 张主图，只能 1 张")
        else:
            ok("图片", "主图唯一")

    # ---------- 6. 视频（可选） ----------
    video = draft.get("video")
    if video:
        dur = video.get("duration_s")
        if _is_number(dur):
            if dur <= 0 or dur > 60:
                err("视频", f"时长 {dur}s 超出 1–60 秒")
            else:
                ok("视频", f"时长 {dur}s（≤60s）")
        size_mb = video.get("size_mb")
        if _is_number(size_mb):
            if size_mb > 10:
                err("视频", f"{size_mb}MB > 10MB（店小秘限制）")
            elif size_mb > 5:
                warn("视频", f"{size_mb}MB > 5MB（部分市场规则写 ≤5MB，以页面提示为准）")
        ar = str(video.get("aspect_ratio") or "")
        if ":" in ar:
            try:
                a, b = (float(x) for x in ar.split(":", 1))
                r = a / b
                if r < 9 / 16 - 1e-6 or r > 16 / 9 + 1e-6:
                    err("视频", f"比例 {ar} 超出 9:16–16:9")
            except (ValueError, ZeroDivisionError):
                warn("视频", f"比例格式无法解析：{ar}")

    # ---------- 7. 变种 ----------
    variants = draft.get("variants") or []
    if variants:
        for i, var in enumerate(variants, 1):
            if not isinstance(var, dict):
                err("变种", f"第 {i} 个变种格式不对")
                continue
            name = str(var.get("name") or "")
            if not name:
                err("变种", f"第 {i} 个变种缺少主题名")
            elif len(name) > 20:
                err("变种", f"变种主题 “{name}” 长度 {len(name)} > 20 字符")
            values = var.get("values") or []
            if not values:
                err("变种", f"变种主题 “{name}” 没有属性值")
            for v in values:
                if len(str(v)) > 35:
                    err("变种", f"变种值 “{v}” 长度 > 35 字符")
        if not any(r["level"] == "error" for r in out if r["item"] == "变种"):
            ok("变种", f"{len(variants)} 个变种主题，命名长度合规")
        if len(variants) > 2:
            err("变种", f"变种主题 {len(variants)} 个 > 2（TikTok 只有变种主题 1/2）")
    else:
        if draft.get("listing_type") == "multi":
            err("变种", "刊登类型为多变种但未填 variants")
        else:
            ok("变种", "单品，无变种")

    # ---------- 8. SKU ----------
    skus = draft.get("skus") or []
    limit = 300 if site in SKU_LIMIT_300 else 100
    if not skus:
        err("SKU", "缺少 SKU 行")
    else:
        if len(skus) > limit:
            err("SKU", f"SKU 数量 {len(skus)} > {limit}（{site or '默认'} 上限）")
        else:
            ok("SKU", f"{len(skus)} 个 SKU（≤{limit}）")
        seen = set()
        problems = 0
        for i, s in enumerate(skus, 1):
            if not isinstance(s, dict):
                err("SKU", f"第 {i} 行不是对象")
                problems += 1
                continue
            code = s.get("sku")
            if code is not None and str(code) != "":
                code = str(code)
                if len(code) > 50:
                    err("SKU", f"第 {i} 行 SKU “{code}” > 50 字符")
                    problems += 1
                if CJK_RE.search(code):
                    err("SKU", f"第 {i} 行 SKU “{code}” 含中文")
                    problems += 1
                if code in seen:
                    err("SKU", f"SKU 重复：{code}")
                    problems += 1
                seen.add(code)
            price = s.get("price_local")
            if not _is_number(price) or price <= 0:
                err("SKU", f"第 {i} 行本地展示价缺失或 ≤0")
                problems += 1
            stock = s.get("stock")
            if not isinstance(stock, int) or isinstance(stock, bool) or stock < 0:
                err("SKU", f"第 {i} 行库存不是非负整数")
                problems += 1
            elif stock > 99999:
                err("SKU", f"第 {i} 行库存 {stock} > 99999")
                problems += 1
        if problems == 0 and skus:
            ok("SKU", "编码/价格/库存逐行合规")

    # ---------- 9. 描述 ----------
    desc = draft.get("description")
    if isinstance(desc, dict):
        text = str(desc.get("text") or "")
        img_count = desc.get("image_count", 0)
    else:
        text = str(desc or "")
        img_count = 0
    tlen = len(text.strip())
    if tlen < 30:
        err("描述", f"描述长度 {tlen} < 30 字符")
    elif tlen > 10000:
        err("描述", f"描述长度 {tlen} > 10000 字符")
    else:
        ok("描述", f"文字 {tlen} 字符（30–10000）")
    if isinstance(img_count, int) and img_count > 30:
        err("描述", f"描述图片 {img_count} 张 > 30 张")
    if URL_RE.search(text):
        warn("描述", "描述含网址/站外链接，属站外引流违规")
    for word in ("whatsapp", "wechat", "telegram", "@gmail", "phone:"):
        if word in text.lower():
            warn("描述", f"描述疑似含联系方式（{word}）")
            break

    # ---------- 10. 包裹 ----------
    w = draft.get("package_weight_kg")
    if not _is_number(w):
        err("重量", "缺少 package_weight_kg")
    elif w < 0.001 or w > 20:
        err("重量", f"{w}kg 超出 0.001–20 kg")
    else:
        ok("重量", f"{w}kg（0.001–20）")

    dims = draft.get("package_dims_cm")
    if isinstance(dims, list) and len(dims) == 3 and all(_is_number(x) for x in dims):
        a, b, c = sorted((float(x) for x in dims), reverse=True)
        bad = []
        if a > 60:
            bad.append(f"最长边 {a} > 60")
        if b > 40:
            bad.append(f"第二长边 {b} > 40")
        if c > 35:
            bad.append(f"最短边 {c} > 35")
        if min(a, b, c) <= 0:
            bad.append("有边长为 0")
        if bad:
            err("尺寸", "；".join(bad) + " cm")
        else:
            ok("尺寸", f"{a:g}×{b:g}×{c:g} cm（≤60/40/35）")
    else:
        err("尺寸", "package_dims_cm 需为 3 个数字 [长, 宽, 高]")

    # ---------- 11. 合规 ----------
    compliance = draft.get("compliance")
    if not isinstance(compliance, dict):
        warn("合规", "未提供 compliance 信息（品牌授权 / 电池申报 / 责任人）")
    elif compliance.get("battery_declared") is None:
        warn("合规", "未申报是否含电池（battery_declared）")
    else:
        ok("合规", f"电池申报：{compliance.get('battery_declared')}")

    return out


def summarize(results: list[dict]) -> dict:
    return {
        "errors": sum(1 for r in results if r["level"] == "error"),
        "warnings": sum(1 for r in results if r["level"] == "warn"),
        "passed": sum(1 for r in results if r["level"] == "ok"),
    }


ICON = {"ok": "✅", "warn": "⚠️", "error": "❌"}


def format_report(results: list[dict]) -> str:
    lines = []
    for r in results:
        lines.append(f"{ICON[r['level']]} [{r['item']}] {r['msg']}")
    s = summarize(results)
    lines.append("─" * 40)
    lines.append(f"通过 {s['passed']} 项｜警告 {s['warnings']} 项｜错误 {s['errors']} 项")
    lines.append("结论：" + ("可保存到待发布（人工点发布）" if s["errors"] == 0 else "不可保存，先修 ❌ 项"))
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="TikTok Shop 上架前 QA 校验")
    p.add_argument("draft", help="草稿 JSON 文件路径")
    p.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = p.parse_args(argv)

    path = Path(args.draft)
    if not path.exists():
        print(f"文件不存在：{path}", file=sys.stderr)
        return 2
    try:
        draft = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"JSON 解析失败：{e}", file=sys.stderr)
        return 2

    results = validate(draft)
    if args.json:
        print(json.dumps({"results": results, "summary": summarize(results)}, ensure_ascii=False, indent=2))
    else:
        print(format_report(results))
    return 0 if summarize(results)["errors"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())