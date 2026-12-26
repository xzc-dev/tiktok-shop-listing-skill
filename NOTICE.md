# 来源与改动声明（NOTICE）

## 来源

本仓库是 [southernspark-nfxh/aliexpress-auto-listing-skill](https://github.com/southernspark-nfxh/aliexpress-auto-listing-skill)（作者：南方星火 SouthernSpark，AGPL-3.0）的衍生作品，改造目标为 **TikTok Shop 跨境店（店小秘 ERP）上架流程**。

原仓库采用 AGPL-3.0 协议（个人非商业免费，商业使用需联系原作者授权）。按照协议要求：

- 本仓库保留原 [LICENSE](LICENSE) 文件及版权声明；
- 本仓库的修改部分同样以 AGPL-3.0 发布，不提供任何商业授权；
- 原作者的品牌、小红书账号、联系方式等仅在本声明中作为出处保留，未用于宣传本仓库。

## 修改内容（相对原仓库）

| 类型 | 内容 |
|------|------|
| 重写 | 12 个 Skill 的规则、字段、检查项全部按 TikTok Shop 跨境店 + 店小秘 TikTok 站点刊登页重写；Skill 统一前缀 `tts-`，目录整理到 `skills/` 下 |
| 新增 | `scripts/pricing.py`：TikTok Shop 分市场定价计算（标准库，可命令行运行） |
| 新增 | `scripts/listing_qa.py`：上架前离线 QA 校验（标题/描述/图片/视频/类目/属性/变种/SKU/重量尺寸） |
| 新增 | `config/markets.json`：US / UK / EU / PH / SG / MY / TH / VN 佣金与手续费预设（含口径日期与出处） |
| 新增 | `tests/` 单元测试、`examples/draft-listing.example.json` 样例草稿 |
| 新增 | `docs/tiktok-shop-listing-rules.md`（规则速查与出处）、`docs/changes-from-aliexpress.md`（改动对照）、`docs/verification-log.md`（实测记录模板） |
| 未迁移 | 原仓库 `aliexpress-store-ops/` 下的速卖通页面参考资料（约 40 份）、`dxm-*` 旧 Skill 目录与 10 个店小秘速卖通页脚本：它们绑定速卖通编辑页（URL 路径、字段名、按钮坐标），不适用于 TikTok 站点编辑页，等 TikTok 页面实测后重写 |

## 说明

- 原仓库中经实测验证的通用经验（CDP 中继、`browser_navigate` 会刷新丢数据、antd 下拉共享池、三振出局等）在 `skills/tts-store-ops/SKILL.md` 中保留并标注“源自原仓库实测，TikTok 编辑页待复核”。
- 本仓库不包含任何店铺账号、Cookie、API Key 或真实订单数据。