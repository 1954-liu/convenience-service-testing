# -*- coding: utf-8 -*-
"""真实浏览器兼容性测试（Playwright 版，覆盖 Chrome / Edge / Firefox）。

与 Selenium 版（tools/run_browser_tests.py）互补：
- Selenium 版验证已安装的 Chrome / Edge；
- 本脚本用 Playwright 补齐 Firefox（Playwright 自带 Firefox 构建，无需管理员权限安装），
  并把三种浏览器 × 三种分辨率做成 9 个组合的完整矩阵。

用法：
    1. 启动被测服务：python tools/serve_load.py 5097
    2. 执行：python tools/run_browser_tests_pw.py
输出：reports/测试/browser-results-pw.json、reports/测试/screenshots-pw/
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "测试"
SHOT_DIR = OUT_DIR / "screenshots-pw"
BASE = "http://127.0.0.1:5097"

VIEWPORTS = {
    "1920x1080": (1920, 1080),
    "1366x768": (1366, 768),
    "375x667": (375, 667),
}

PAGES = [
    ("首页", "/", "h1"),
    ("服务列表", "/services/", ".card"),
    ("登录页", "/auth/login", 'input[name="username"]'),
]

# Chrome / Edge 使用本机已安装的浏览器（channel），Firefox 用 Playwright 自带构建
BROWSERS = [
    ("Chrome", "chromium", {"channel": "chrome"}),
    ("Edge", "chromium", {"channel": "msedge"}),
    ("Firefox", "firefox", {}),
]

OVERFLOW_JS = "document.documentElement.scrollWidth - window.innerWidth"


def run():
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as playwright:
        for name, engine, options in BROWSERS:
            launcher = getattr(playwright, engine)
            try:
                browser = launcher.launch(headless=True, **options)
            except Exception as exc:
                results.append({"browser": name, "error": str(exc)[:300], "viewports": []})
                print(f"{name}: 启动失败 - {str(exc)[:120]}")
                continue

            browser_rows = []
            for viewport_key, (width, height) in VIEWPORTS.items():
                page = browser.new_page(viewport={"width": width, "height": height})
                page_rows = []
                for page_name, path, selector in PAGES:
                    page.goto(BASE + path, wait_until="load")
                    title_ok = bool(page.title())
                    try:
                        visible = page.locator(selector).first.is_visible(timeout=3000)
                    except Exception:
                        visible = False
                    overflow = page.evaluate(OVERFLOW_JS)
                    ok = title_ok and visible and overflow <= 2
                    page_rows.append({
                        "page": page_name,
                        "path": path,
                        "title_ok": title_ok,
                        "key_element_visible": visible,
                        "overflow_px": overflow,
                        "ok": ok,
                    })
                    page.screenshot(path=str(SHOT_DIR / f"{name}_{viewport_key}_{page_name}.png"))
                page.close()
                viewport_ok = all(row["ok"] for row in page_rows)
                browser_rows.append({"viewport": viewport_key, "pages": page_rows, "viewport_ok": viewport_ok})
                print(f"{name} {viewport_key}: {'PASS' if viewport_ok else 'FAIL'} " +
                      " | ".join(f"{row['page']}={row['overflow_px']}px" for row in page_rows))

            browser.close()
            results.append({"browser": name, "viewports": browser_rows})

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "browser-results-pw.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    combos = [item for item in results if item.get("viewports")]
    total = sum(len(item["viewports"]) for item in combos)
    ok = sum(1 for item in combos for row in item["viewports"] if row["viewport_ok"])
    print(f"\n组合通过 {ok}/{total}（浏览器 × 分辨率）")
    return 0 if total and ok == total else 1


if __name__ == "__main__":
    sys.exit(run())
