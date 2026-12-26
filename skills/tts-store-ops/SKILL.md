---
name: tts-store-ops
description: TikTok Shop 跨境店上架总控——架构、铁律、模块划分、已知坑点（店小秘 TikTok 站点刊登页）
domain: ecommerce
triggers:
  - 用户说"上架 TikTok 产品"、"TikTok 上品"、"帮我把这个产品发到 TikTok Shop"
  - 需要了解整套 TikTok Shop 上架技能包的架构和规则
---

# TikTok Shop 跨境店上架 · 总控

> 适用：TikTok Shop 跨境店（POP 站点店铺），ERP 用**店小秘**的 TikTok 站点产品刊登页。
> 规则依据：TikTok Shop 官方商品发布规则 + 店小秘帮助中心 TikTok 刊登文档（口径 2026-12）。
> 页面实测：⚠️ 店小秘 TikTok 编辑页的 DOM 选择器 / 按钮坐标**尚未实测**，下文标“待复核”的经验来自同一 ERP 的速卖通编辑页。

## 一、架构

```
店小秘 TikTok 站点产品 – 编辑页（单页 + 锚点导航）
  ├── 0   启动与登录      → tts-startup
  ├── 0.5 1688 采集       → tts-collection
  ├── 1   基本信息        → tts-basic-info      （店铺账号 / 刊登类型 / 产品标题 / 产品分类）
  ├── 2   产品属性        → tts-attributes      （带 * 必填）
  ├── 3   图片信息        → tts-images-video    （主图 ≤9 / 视频 / 变体图）
  ├── 4   变种信息        → tts-variants-sku    （变种主题 / SKU / 本地展示价 / 库存）
  ├── 5   产品描述        → tts-description     （≤10000 字符 / ≤30 图）
  ├── 6   物流和保修      → tts-logistics       （重量 / 尺寸 / 货到付款）
  ├── 7   合规            → tts-compliance      （品牌 / 电池 / 责任人 / 认证）
  └── QA  全字段校验      → tts-qa-check        （+ scripts/listing_qa.py）
```

## 二、铁律（最高优先级）

1. **编辑页绝不刷新 / 不重开。** 刷新即丢数据，上架期间禁止 `browser_navigate`。
2. **断连后先 `Target.getTargets` 检查已有标签页**，确认哪个标签页有已填数据，再 `Target.activateTarget` 激活；不要新建页。
3. **所有星号字段必填**，少一个都不算完成；非星号字段能填也填。
4. **三振出局。** 同一操作连续失败 3 次 → 停手汇报，不要死磕。
5. **对外发布动作不自动化。** 脚本只做到“保存 → 待发布”，**发布 / 定时发布由人工点击确认**。
6. **不确定的事实不问用户、不编造。** 能从 1688 页面读到的就自己读；读不到（验证码 / 登录失效）再问。
7. **先校验再保存。** 保存前跑 `tts-qa-check`，用 `scripts/listing_qa.py` 过一遍硬规则。

> 第 1、2、4 条源自原仓库（速卖通版）在店小秘编辑页的实测；TikTok 编辑页是否同样适用**待复核**，复核前按同样标准执行。

## 三、模块状态

| 模块 | Skill | 规则来源 | 页面实测 |
|------|-------|----------|----------|
| 启动 | `tts-startup` | 通用 CDP | ⚠️ 待复核 |
| 采集 | `tts-collection` | 店内帮助文档 | ⚠️ 待实测 |
| 基本信息 | `tts-basic-info` | 店小秘文档 + TikTok 规则 | ⚠️ 待实测 |
| 属性 | `tts-attributes` | TikTok 规则 | ⚠️ 待实测 |
| 图片视频 | `tts-images-video` | 店小秘文档 + TikTok 规则 | ⚠️ 待实测 |
| 变种 SKU | `tts-variants-sku` | 店小秘文档 + TikTok 规则 | ⚠️ 待实测 |
| 描述 | `tts-description` | TikTok 规则 | ⚠️ 待实测 |
| 物流 | `tts-logistics` | 店小秘文档 | ⚠️ 待实测 |
| 合规 | `tts-compliance` | TikTok 规则 | ⚠️ 待实测 |
| QA | `tts-qa-check` | 规则 + 脚本 | ✅ 脚本已跑通 |

## 四、已知坑点（通用经验，TikTok 编辑页待复核）

1. `browser_navigate` 会刷新已有标签页导致数据丢失 → 断连后用 `Target.activateTarget` 切回。
2. 页面快照可能被截断 → 用 CDP `Runtime.evaluate` 全页扫描代替。
3. 店小秘基于 antd：多个 `ant-select` 的下拉框可能同时在 DOM 里，`querySelectorAll('.ant-select-dropdown')` 会拿错 → 逐字段操作、每次关掉下拉、取最后一个。
4. 原生 `<select>` 用 Playwright `select_option`，不要用 JS 改 `value`。
5. 登录后可能弹全屏公告，拦截点击 → 操作前先清掉 `.ant-modal-wrap`、`.notice-list-modal` 一类遮罩。
6. 一键翻译一般要点两次（第一次选语言，第二次提交）。
7. 填完每个字段立即读回验证，不要等最后一起查。

## 五、禁止事项

- 不刷单、不诱导评价、不虚假宣传、不重复铺货、不把不同类目/品牌的商品合并到一个链接。
- 不把未验证的选择器写成“已验证”；每次实测后更新 `docs/verification-log.md`。

---

*作者：xzc-dev（TikTok Shop 版改造）｜原版：南方星火 SouthernSpark《速卖通自动上架技能包》（AGPL-3.0）*