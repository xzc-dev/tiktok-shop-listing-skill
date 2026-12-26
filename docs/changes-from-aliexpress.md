# 从速卖通版到 TikTok Shop 版：改动对照

原仓库：`aliexpress-auto-listing-skill`（15 个 Skill，面向速卖通 + 店小秘）。
本仓库：12 个 Skill（`skills/` 目录），面向 TikTok Shop 跨境店 + 店小秘 TikTok 站点刊登页。

## 一、Skill 对照

| 原 Skill（速卖通版） | 新 Skill（TikTok Shop 版） | 改动 |
|----------------------|----------------------------|------|
| `aliexpress-store-ops`（主控，33KB） | `tts-store-ops` | 重写：只保留通用铁律与 CDP 经验（标注“源自原仓库实测”），速卖通规则全部换成 TikTok 规则 |
| `dxm-listing-workflow` | `tts-listing-workflow` | 重写：9 模块 → 8 模块，去掉“区域调价”“店小秘信息（只读）”“模板信息（运费/服务模板）”，新增“物流和保修”“合规” |
| `dxm-startup` | `tts-startup` | 重写：去掉 WSL/Relay2 双中继链路的硬依赖，改为本机 Chrome `--remote-debugging-port=9222` 直连说明 + 登录检查（店小秘 / 1688） |
| `dxm-collection` | `tts-collection` | 重写：采集箱入口改为 TikTok 站点采集箱；1688 参数提取规则保留并简化为可核查版本 |
| `dxm-basic-info` | `tts-basic-info` | 重写：标题“纯英文 ≤128” → “站点语言 25–255（巴墨 300）+ 禁用词”；新增店铺账号选择、刊登类型（单品/多变种） |
| `dxm-dianxiaomi-info` | 合并进 `tts-basic-info` | 只读的来源 URL / 店小秘分类，作为一节的说明 |
| `dxm-attributes` | `tts-attributes` | 重写：速卖通 9 个固定星号属性 → TikTok 按类目动态必填属性（带 * 必填）+ 品牌/产地/电池等常见属性 |
| `dxm-product-images` | `tts-images-video` | 重写：6 张主图裁 800 → ≤9 张 1:1、≥600×600、主图纯色底且商品占比 ≥60%、视频 ≤60 秒 / ≤10MB、变体图规则 |
| `dxm-sku-pricing` | `tts-variants-sku` | 重写：零售价/货值双列 → 本地展示价（税后）；新增变种主题命名限制、300 SKU 上限、SKU ≤50 字符且不能中文、库存 ≤99999、预售 |
| `dxm-pc-description` | `tts-description` | 重写：PC 描述模板 → TikTok 商品描述（≥30 字符、≤10000 字符、≤30 图、3–5 个卖点各 ≤250 字符） |
| `dxm-packaging` | 合并进 `tts-logistics` | 重写：重量 0.001–20 kg、三边 60/40/35 cm、货到付款、仓库/物流服务 |
| `dxm-templates`（运费模板 + 服务模板） | 删除 | 速卖通专属，TikTok 站点刊登页没有对应字段 |
| `dxm-other-info`（海关监管 / 欧盟责任人 / 是否含关税报价 / 品牌制造商） | `tts-compliance` | 重写：改为品牌授权、电池/危险品申报、责任人/制造商、认证资质（按市场/类目） |
| `dxm-qa-check` | `tts-qa-check` | 重写检查项 + 新增离线脚本 `scripts/listing_qa.py` |

## 二、被删除的速卖通专属内容

- 速卖通编辑页 URL（`/web/smt/...`）、`#basicInfo` 等锚点、按钮坐标：TikTok 站点编辑页结构与 URL 不同，坐标类经验不能复用。
- “零售价 = 货值”双列字段、区域调价、运费模板、服务模板、欧盟/土耳其责任人、海关监管属性（默认 3）、是否含关税报价。
- 大段 1688 类目固定属性枚举（液晶显示、最大出餐量等）：TikTok 按类目动态出属性，改为“按类目读取必填项”的流程。
- 原仓库 `aliexpress-store-ops/references/` 约 40 份页面级参考资料：未迁移，等 TikTok 编辑页实测后再按需重写。

## 三、新写的部分（原仓库没有）

| 文件 | 说明 |
|------|------|
| `scripts/pricing.py` | TikTok Shop 分市场定价：按“成本 ÷ (1 − 各费率 − 目标净利)”倒推售价，输出费用拆解 |
| `scripts/listing_qa.py` | 上架前草稿 JSON 硬规则校验，输出 ❌ 错误 / ⚠️ 警告 / ✅ 通过 |
| `config/markets.json` | 8 个市场的佣金、交易手续费预设，带口径日期 |
| `tests/` | 两个脚本的单元测试（标准库 unittest） |
| `examples/draft-listing.example.json` | 草稿样例 |
| `docs/tiktok-shop-listing-rules.md` | 规则速查 + 出处 |

## 四、定价口径变化

原版（速卖通）：

```
零售价 = (1688 成本价 + ¥5) × 1.02 ÷ 0.413
（1.02 = 退货率 2%，0.413 = 1 − 平台 30% − 其他 21% − 净利 20%）
```

新版（TikTok Shop，分市场）：

```
售价 = (采购成本 + 国内运费 + 国际物流成本)
       ÷ (1 − 平台佣金率 − 交易手续费率 − 达人佣金率 − 收款费率 − 退货损耗率 − 目标净利率)
```

原因：TikTok Shop 的费用随市场、类目变化（美国佣金 6%，英国/欧盟 9%，东南亚各国有自己的佣金区间和交易手续费），达人佣金是卖家自设的变量，单一常数公式会算错。

## 五、保持不变的通用经验（源自原仓库实测）

- 编辑页绝不刷新 / 重开（`browser_navigate` 会刷新丢数据）；
- 断连后先用 `Target.getTargets` 检查已有标签页；
- 星号字段必须全部填完才算完成，同一操作失败 3 次停手汇报；
- 保存后的“发布 / 定时发布”由人工点击；
- 店小秘基于 antd 的页面：`ant-select` 下拉共享池、原生 `<select>` 要用 `select_option`、`ant-modal-wrap` 可能拦截点击等。