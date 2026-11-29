# -*- coding: utf-8 -*-
"""真实浏览器兼容性测试（测试实验四 · 兼容性）。

对已安装的浏览器（Chrome / Edge）在三种分辨率下打开关键页面，检查：
1. 页面标题正确加载；
2. 无横向溢出（scrollWidth <= innerWidth，移动端布局是否破版）；
3. 关键元素可见（导航栏、服务卡片、表单输入框）；
4. 保存截图作为证据。

用法：python tools/run_browser_tests.py
前置：先启动服务（python tools/serve_load.py 5097 或 flask run）
输出：reports/测试/browser-results.json 与 reports/测试/screenshots/
"""
import json
import sys
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "测试证据"
SHOT_DIR = OUT_DIR / "screenshots"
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

BROWSERS = {
    "Chrome": (webdriver.Chrome, ChromeOptions),
    "Edge": (webdriver.Edge, EdgeOptions),
    "Firefox": (webdriver.Firefox, FirefoxOptions),
}

# 真机 Firefox 与 geckodriver（Selenium Manager 需联网下载驱动，本机 GitHub 不可达，改用本地驱动）
FIREFOX_BINARY = Path(r"D:\firefox\firefox.exe")
GECKODRIVER = Path(r"D:\张洪\drivers\geckodriver\geckodriver.exe")

OVERFLOW_JS = "return document.documentElement.scrollWidth - window.innerWidth;"


def make_driver(name):
    driver_cls, options_cls = BROWSERS[name]
    options = options_cls()
    if name == "Firefox":
        options.add_argument("-headless")
        if FIREFOX_BINARY.exists():
            options.binary_location = str(FIREFOX_BINARY)
        service = FirefoxService(executable_path=str(GECKODRIVER)) if GECKODRIVER.exists() else None
        return driver_cls(options=options, service=service) if service else driver_cls(options=options)
    for arg in ("--headless=new", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
                "--disable-extensions", "--log-level=3"):
        options.add_argument(arg)
    return driver_cls(options=options)


def check(driver, name, viewport_key):
    width, height = VIEWPORTS[viewport_key]
    driver.set_window_size(width, height)
    rows = []
    for page_name, path, selector in PAGES:
        driver.get(BASE + path)
        driver.implicitly_wait(0)
        overflow = driver.execute_script(OVERFLOW_JS)
        try:
            elements = driver.find_elements("css selector", selector)
            visible = any(el.is_displayed() for el in elements)
        except Exception:
            visible = False
        page_source_ok = bool(driver.title)
        ok = page_source_ok and visible and overflow <= 2
        rows.append({
            "page": page_name,
            "path": path,
            "title_ok": page_source_ok,
            "key_element_visible": visible,
            "overflow_px": overflow,
            "ok": ok,
        })
        shot = SHOT_DIR / f"{name}_{viewport_key}_{page_name}.png"
        driver.save_screenshot(str(shot))
    return rows


def main():
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for name in BROWSERS:
        try:
            driver = make_driver(name)
        except Exception as exc:  # 驱动缺失等情况
            results.append({"browser": name, "error": str(exc)[:200], "viewports": []})
            print(f"{name}: 启动失败 - {str(exc)[:120]}")
            continue
        try:
            for viewport_key in VIEWPORTS:
                rows = check(driver, name, viewport_key)
                passed = all(row["ok"] for row in rows)
                results.append({"browser": name, "viewport": viewport_key, "pages": rows,
                                "viewport_ok": passed})
                print(f"{name} {viewport_key}: {'PASS' if passed else 'FAIL'} " +
                      " | ".join(f"{row['page']}={row['overflow_px']}px" for row in rows))
        finally:
            driver.quit()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "browser-results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    total = sum(1 for item in results if item.get("viewport"))
    ok = sum(1 for item in results if item.get("viewport_ok"))
    print(f"\n组合通过 {ok}/{total}（浏览器 × 分辨率）")
    return 0 if ok == total and total > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
