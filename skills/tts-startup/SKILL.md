---
name: tts-startup
description: TikTok Shop 上架——启动模块：Chrome 调试端口 + 登录检查（店小秘 / 1688）
domain: ecommerce
triggers:
  - 用户说"开始上架"、"连接浏览器"、"启动Chrome"、"登录店小秘"
  - CDP 连不上 / 需要检查店小秘、1688 是否已登录时
---

# 启动模块：Chrome 调试端口 + 登录检查

## Step A：启动带调试端口的 Chrome（Windows）

```powershell
# 先用独立用户目录启动，避免和日常 Chrome 冲突
& "C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --remote-debugging-port=9222 `
  --user-data-dir="C:\Users\<你的用户名>\Desktop\chrome-debug"
```

⚠️ 必须用独立的 `--user-data-dir`，默认 profile 绑不上 9222。

## Step B：验证链路

浏览器打开 `http://127.0.0.1:9222/json/version`，能看到 `webSocketDebuggerUrl` 就说明通了。

Playwright / CDP 连接：

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
    ctx = browser.contexts[0]
    pages = ctx.pages
    for pg in pages:
        print(pg.title, pg.url)
```

## Step C：登录检查

| 系统 | 检查方式 | 未登录怎么办 |
|------|----------|--------------|
| 店小秘 | 打开店小秘首页，页面出现你的账号名 / 产品菜单即可 | 右上角二维码登录（用户扫码，只需一次） |
| 1688 | 打开任意 1688 商品页，看是否有“登录”按钮 | 用户手动登录（验证码无法自动化） |
| TikTok Shop 店铺后台 | 一般不需要直接开；店小秘里已授权店铺即可 | 若发布报 `logistics service unreachable`，去 TikTok 店铺后台配置物流服务 |

## Step D：打开 TikTok 站点产品页

- 入口：店小秘 → 产品 → TikTok 站点产品（采集箱 / 待发布 / 创建产品）。
- 采集箱链接格式按店小秘实际页面为准（速卖通版是 `/web/smt/smtProductList/draft`，TikTok 站点路径**待实测后补在这里**）。

## 断连恢复

1. `Target.getTargets` 列出所有标签页；
2. 找到店小秘编辑页（看 title / URL），`Runtime.evaluate` 读页面状态确认数据还在；
3. `Target.closeTarget` 关掉空白/重复页；
4. `Target.activateTarget` 激活正确标签页；
5. **不要用 `browser_navigate` 切回**，它会刷新页面。

---

*作者：xzc-dev（TikTok Shop 版改造）｜原版：南方星火 SouthernSpark（AGPL-3.0）*