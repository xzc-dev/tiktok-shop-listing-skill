# TikTok Shop 跨境店上架技能包

把 **1688 采集 → 店小秘 TikTok 站点 → 编辑 → QA → 待发布** 这条上架链路，拆成 12 个 AI Agent Skill，交给能操作浏览器的 AI 助手（Codex / Claude Code 等）按模块执行。

> 本仓库基于 [southernspark-nfxh/aliexpress-auto-listing-skill](https://github.com/southernspark-nfxh/aliexpress-auto-listing-skill)（AGPL-3.0）改造为 **TikTok Shop 跨境店** 版本：重写了全部 Skill 规则与字段、替换了定价模型、新增了离线校验与定价脚本。来源与逐项改动见 [NOTICE.md](NOTICE.md)、[docs/changes-from-aliexpress.md](docs/changes-from-aliexpress.md)。

🔗 **在线演示**：<https://xzc-dev.github.io/tiktok-shop-listing-skill/> —— 工作流（12 个 Skill 可点开看规则）、定价计算器、上架前 QA 校验，纯前端、不用登录，演示数据。

---

## 为什么做这件事

做 TikTok Shop 跨境店，1688 一件代发铺货，单个商品在店小秘里要填十几个模块：标题、类目、类目属性、9 张主图、变体、SKU 价格库存、描述、包裹重量尺寸、合规信息…… 手工上 150 款就是几十个小时，而且最容易出错的是**类目错放、属性漏填、主图不合规**——这些都是会被平台驳回甚至处罚的硬规则。

这套 Skill 把上架流程变成 AI 能照着执行的 SOP：

- **AI 负责判断**：翻译标题、匹配类目、推断属性、写卖点描述；
- **Skill（本仓库）负责规程**：每个模块填什么、填到什么标准算合格、哪些字段必须人工确认；
- **脚本负责确定性计算**：定价公式、上架前 QA 校验（可离线运行，不依赖账号）。

---

## 工作流总览（5 阶段）

```
阶段 0  启动   → tts-startup           Chrome CDP + 登录检查（店小秘 / 1688）
阶段 1  采集   → tts-collection        1688 搜索 → 采集到店小秘 TikTok 站点采集箱
阶段 2  编辑   → tts-listing-workflow  编排 8 个编辑模块（见下表）
阶段 3  审核   → tts-qa-check          全字段扫描 + scripts/listing_qa.py 硬规则校验
阶段 4  保存   → 保存到“待发布”         发布/定时发布由人工确认后点击
```

| # | Skill | 负责什么 | 对应店小秘 TikTok 刊登页 |
|---|-------|---------|--------------------------|
| 总控 | `tts-store-ops` | 架构、铁律、踩坑记录 | 全局 |
| 编排 | `tts-listing-workflow` | 8 个模块的调用顺序与收尾 | 全局 |
| 0 | `tts-startup` | Chrome 调试端口 + 登录检查 | 登录页 |
| 0.5 | `tts-collection` | 1688 采集 + 成本/重量参数提取 | 采集箱 |
| 1 | `tts-basic-info` | 店铺账号、刊登类型、产品标题、产品分类 | 基本信息 |
| 2 | `tts-attributes` | 类目属性（带 * 必填） | 产品属性 |
| 3 | `tts-images-video` | 主图 ≤9 张、1:1、主图规范、视频、变体图 | 图片信息 |
| 4 | `tts-variants-sku` | 变种主题、SKU、本地展示价、库存、预售 | 变种属性 / 变种信息 |
| 5 | `tts-description` | 商品描述（≤10000 字符、≤30 图、3–5 个卖点） | 产品信息 |
| 6 | `tts-logistics` | 包裹重量、尺寸上限、货到付款 | 物流和保修 |
| 7 | `tts-compliance` | 品牌授权、电池/危险品、责任人、认证 | 产品属性 / 合规 |
| QA | `tts-qa-check` | 星号字段全覆盖 + 硬规则校验 + 报告 | 全页 |

---

## TikTok Shop 硬规则速查（写进 Skill 的底线）

依据 TikTok Shop 官方商品发布规则与店小秘 TikTok 刊登文档整理，完整出处见 [docs/tiktok-shop-listing-rules.md](docs/tiktok-shop-listing-rules.md)。

| 项目 | 硬性要求 |
|------|---------|
| 产品标题 | 站点语言；25–255 字符（巴西/墨西哥上限 300）；不得含促销词、卖家名、站外平台名、特殊符号 |
| 商品描述 | ≥30 字符，≤10000 字符；≤30 张图；建议 3–5 个卖点，每个 ≤250 字符 |
| 主图 | ≤9 张、1:1、彩色清晰；尺寸 ≥600×600（店小秘要求 >300×300）；主图纯色底（推荐白）、商品占比 ≥60%、展示正面完整外观 |
| 视频 | 最多 1 个；时长 ≤60 秒；9:16–16:9；店小秘限制 ≤10MB |
| 类目 | 必须选到叶子类目，且与店铺主营类目一致，错放会被下架/处罚 |
| 属性 | 带 * 的类目属性必填，不同类目字段不同 |
| 变种 | 主题名 ≤20 字符、属性值 ≤35 字符；SKU 总数 ≤300（欧美日墨等），其他区域 100；仅变种主题 1 可加变体图，且要么全加要么全不加 |
| SKU | 非必填，≤50 字符、不能写中文；库存 ≤99999 |
| 重量尺寸 | 重量 0.001–20 kg；尺寸：最长边 ≤60、第二长边 ≤40、最短边 ≤35 cm |
| 定价 | 本地展示价为税后最终售价；禁止异常定价、短期大幅调价 |

---

## 定价工具（scripts/pricing.py）

TikTok Shop 的费用结构和速卖通不一样：分市场、分类目的平台佣金，叠加交易手续费、达人佣金、收款服务费和退货损耗。所以原来的“一刀切除以 0.413”不再适用，改成**按市场取费率、倒推含税售价**：

```
售价 = (采购成本 + 国内运费 + 国际物流成本)
       ÷ (1 − 平台佣金率 − 交易手续费率 − 达人佣金率 − 收款费率 − 退货损耗率 − 目标净利率)
```

```bash
# 美国站：采购 30 元、国内运费 5 元、国际物流 40 元、达人佣金 10%、目标净利 20%
python scripts/pricing.py --market US --cost 30 --domestic-ship 5 --intl-ship 40 --creator-rate 0.10 --target-profit 0.20
```

市场费率预设放在 `config/markets.json`（US / UK / EU / PH / SG / MY / TH / VN），每个数字带口径日期和出处说明；实际费率以卖家中心对应店铺、对应类目为准，可用 `--commission`、`--transaction` 覆盖。

---

## 上架前 QA 工具（scripts/listing_qa.py）

把整理好的商品草稿写成 JSON（样例见 `examples/draft-listing.example.json`），一条命令按 TikTok Shop 规则逐项检查：

```bash
python scripts/listing_qa.py examples/draft-listing.example.json
```

检查项：标题长度/违禁词/非站点语言字符、描述长度与配图数量、主图数量与尺寸、主图白底与占比、视频时长与大小、类目是否叶子、必填属性是否齐全、变体命名长度、SKU 数量/编码/价格/库存、包裹重量与三边尺寸。

除 Python 3 标准库外零依赖；自带单元测试：

```bash
python -m unittest discover -s tests -v
```

---

## 快速开始

1. 把 `skills/` 下 12 个目录拷到你的 AI 助手技能目录（如 `~/.codex/skills/` 或 `~/.claude/skills/`）。
2. 按 `skills/tts-startup/SKILL.md` 启动 Chrome 调试端口，在店里登录店小秘（二维码登录，只需一次）。
3. 对 AI 说：“帮我上架这个产品”，并把 1688 链接或关键词给它。
4. AI 按 `tts-listing-workflow` 依次执行各模块，最后跑 `tts-qa-check` 出报告。
5. 人工检查后点“发布 / 定时发布”。**所有对外发布动作都不自动化，必须由人确认。**

---

## 相对速卖通版改了什么

- **平台字段整体替换**：速卖通特有的欧盟责任人 / 土耳其责任人 / 海关监管属性 / 运费模板 / 服务模板 / 零售价+货值双列，全部换成 TikTok Shop 的店铺与站点、本地展示价、变种主题、货到付款、包裹限制等字段。
- **标题规则**：从“纯英文 ≤128 字符”改为“站点语言 25–255 字符（巴墨 300）+ 禁用促销词/站外引流”。
- **图片规则**：从“6 张主图裁 800×800”改为“≤9 张 1:1、≥600×600、主图纯色底且商品占比 ≥60%、可加 1 个 ≤60 秒视频”。
- **变种与 SKU**：新增变种主题命名限制、变体图规则、300 SKU 上限、本地展示价（税后）口径。
- **物流**：新增重量 0.001–20 kg、三边上限 60/40/35 cm、货到付款开关。
- **定价模型**：从单一公式改为分市场费率模型 + 可执行脚本。
- **新增**：`scripts/listing_qa.py` 离线 QA、`scripts/pricing.py` 定价计算、`config/markets.json` 费率预设、单元测试。

逐项对照表见 [docs/changes-from-aliexpress.md](docs/changes-from-aliexpress.md)。

---

## 验证状态（不藏着）

| 部分 | 状态 |
|------|------|
| TikTok Shop 平台规则、店小秘 TikTok 刊登字段 | ✅ 已按官方文档核对（2026-12） |
| 定价脚本、QA 脚本 | ✅ 本机跑通，单元测试通过 |
| 店小秘 **TikTok 站点** 编辑页的 DOM 选择器 / 按钮坐标 | ⚠️ 待实测：编辑页结构与速卖通版不同，需要账号实测后补选择器与坑点 |
| 完整上架闭环 | ⚠️ 待实测，记录模板见 `docs/verification-log.md` |

---

## 目录结构

```
tiktok-shop-listing-skill/
├── README.md
├── LICENSE                  # AGPL-3.0（沿用原仓库协议）
├── NOTICE.md                # 来源与改动声明
├── config/markets.json      # 各市场佣金/手续费预设
├── docs/
│   ├── index.html           # 在线演示页（GitHub Pages）
│   ├── tiktok-shop-listing-rules.md
│   ├── changes-from-aliexpress.md
│   └── verification-log.md
├── skills/                  # 12 个 Skill
├── scripts/
│   ├── pricing.py
│   └── listing_qa.py
├── tests/
└── examples/draft-listing.example.json
```

---

## 许可

沿用原仓库的 AGPL-3.0（见 [LICENSE](LICENSE)）。原项目版权归 南方星火 SouthernSpark 所有，本仓库的修改部分同样以 AGPL-3.0 发布。商业使用授权请联系原项目作者。