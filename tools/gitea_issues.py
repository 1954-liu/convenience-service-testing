# -*- coding: utf-8 -*-
"""把测试过程中发现的缺陷建成本地 Gitea 的 issue，并走完生命周期（新建→确认→修复→验证→关闭）。

对应实验五要求 2、3：使用缺陷管理工具记录缺陷并跟踪生命周期。
本机无 Jira/Bugzilla 环境，用自建 Gitea（GitHub Issues 同构的 API 与工作流）承担该职责。

用法：
    set GITEA_TOKEN=<在 gitea 上生成的访问令牌>
    python tools/gitea_issues.py [--base-url http://127.0.0.1:3300]
输出：
    reports/测试/issues/gitea-issues.json   （issue 列表与状态快照）
    reports/测试/issues/README.md           （issue 编号 ↔ BUG 编号对照）
"""
import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "reports" / "测试" / "issues"
BASE_URL = "http://127.0.0.1:3300"
OWNER = "qa"
REPO = "convenience-service"

DEFECTS = [
    {
        "bug_id": "BUG-01",
        "title": "[服务查询] 超长关键词提示后输入框被清空",
        "labels": ["severity/minor", "priority/P3", "module/services"],
        "body": (
            "**发现来源**：测试实验一 黑盒功能测试（TC-QUERY-04）\n\n"
            "**重现步骤**\n1. 进入服务查询页\n2. 输入 51 个字符的关键词\n3. 点击搜索\n\n"
            "**预期结果**：提示「关键词长度不能超过 50 个字符」，输入框保留原输入便于修改\n\n"
            "**实际结果**：提示正常出现，但输入框被清空\n\n"
            "**根因**：services/routes.py 校验失败后把 keyword 置为空串\n\n"
            "**修复**：校验失败时保留原始输入（构造实验五 R3，提交 45586a9）\n\n"
            "**验证**：重跑黑盒脚本 TC-QUERY-04 通过，回归用例 test_service_search_rejects_too_long_keyword 通过"
        ),
    },
    {
        "bug_id": "BUG-02",
        "title": "[后台管理] 预约列表只显示 user_id，不显示用户名",
        "labels": ["severity/major", "priority/P2", "module/admin"],
        "body": (
            "**发现来源**：测试实验一 黑盒功能测试（TC-ADMIN-05）\n\n"
            "**重现步骤**\n1. 以管理员登录\n2. 进入「预约管理」页面\n\n"
            "**预期结果**：「用户」列显示预约人用户名（如 tester）\n\n"
            "**实际结果**：只显示数字 user_id（如 2）\n\n"
            "**根因**：AppointmentRecord 未携带用户名，模板只能渲染 ID\n\n"
            "**修复**：DTO 增加 user_name，仓储 join users（构造实验五 R4，提交 45586a9）\n\n"
            "**验证**：重跑黑盒脚本 TC-ADMIN-05 通过；集成用例 test_i3_new_appointment_visible_in_admin 通过"
        ),
    },
    {
        "bug_id": "BUG-03",
        "title": "[在线预约接口] 预约服务未校验用户存在性，可产生孤儿预约",
        "labels": ["severity/major", "priority/P2", "module/appointments", "type/interface"],
        "body": (
            "**发现来源**：测试实验三 集成测试（集成点 1：用户管理 → 在线预约）\n\n"
            "**重现步骤**：直接调用 AppointmentService.create(user_id=不存在的 id, ...)\n\n"
            "**预期结果**：拒绝创建，或由数据库外键拦截\n\n"
            "**实际结果**：SQLite 默认不校验外键，成功插入孤儿预约\n\n"
            "**根因**：接口协作缺口——用户管理负责身份、预约模块负责预约，无人校验「预约必须属于真实用户」\n\n"
            "**修复**：为 SQLite 连接启用 PRAGMA foreign_keys=ON（测试实验三，提交 2056f38）\n\n"
            "**验证**：新增回归用例 test_i1_orphan_appointment_blocked_by_foreign_key 通过\n\n"
            "**遗留**：建议给 AppointmentService 注入 UserRepository 做业务层显式校验"
        ),
    },
]

LIFECYCLE = {
    "BUG-01": [
        ("确认：已在测试环境复现，判定为服务查询路由的输入保留问题", ["status/confirmed"]),
        ("修复：构造实验五 R3 保留原始输入（提交 45586a9）", ["status/fixed"]),
        ("验证：黑盒脚本复测 27/27 通过，回归用例通过", ["status/verified"]),
    ],
    "BUG-02": [
        ("确认：已在测试环境复现，判定为后台模板展示字段缺失", ["status/confirmed"]),
        ("修复：AppointmentRecord 增加 user_name 并 join users（提交 45586a9）", ["status/fixed"]),
        ("验证：黑盒脚本 TC-ADMIN-05 通过，集成用例通过", ["status/verified"]),
    ],
    "BUG-03": [
        ("确认：归属分析为接口协作问题（两个模块单独看都正确）", ["status/confirmed"]),
        ("修复：启用 SQLite 外键约束兜底（提交 2056f38）", ["status/fixed"]),
        ("验证：新增孤儿预约回归用例通过", ["status/verified"]),
    ],
}

LABELS = [
    ("severity/blocker", "d73a4a"), ("severity/critical", "b60205"), ("severity/major", "fbca04"),
    ("severity/minor", "0e8a16"),
    ("priority/P0", "b60205"), ("priority/P1", "d93f0b"), ("priority/P2", "fbca04"), ("priority/P3", "c2e0c6"),
    ("module/services", "1d76db"), ("module/admin", "5319e7"), ("module/appointments", "0e8a16"),
    ("type/interface", "d4c5f9"),
    ("status/confirmed", "ededed"), ("status/fixed", "0e8a16"), ("status/verified", "0075ca"),
]


class Gitea:
    def __init__(self, base_url, token):
        self.base = base_url.rstrip("/") + "/api/v1"
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"token {token}", "Content-Type": "application/json"})

    def _call(self, method, path, **kwargs):
        resp = self.session.request(method, self.base + path, timeout=30, **kwargs)
        if resp.status_code >= 300:
            raise RuntimeError(f"{method} {path} -> {resp.status_code}: {resp.text[:300]}")
        return resp.json() if resp.text else {}

    def ensure_repo(self):
        """确保仓库存在。

        auto_init 设为 False：空仓库不会触发 pre-receive 钩子（Windows 下 git 钩子
        可能存在执行权限问题），而 issue 功能不依赖初始提交。
        """
        try:
            return self._call("GET", f"/repos/{OWNER}/{REPO}")
        except RuntimeError:
            return self._call("POST", "/user/repos", json={"name": REPO, "auto_init": False,
                                                           "description": "便民服务系统缺陷跟踪"})

    def ensure_labels(self):
        """创建缺失的标签，并返回 name → id 映射（Gitea 的 issue 接口要传标签 id）。"""
        existing = {label["name"]: label["id"] for label in self._call("GET", f"/repos/{OWNER}/{REPO}/labels")}
        for name, color in LABELS:
            if name not in existing:
                created = self._call(
                    "POST", f"/repos/{OWNER}/{REPO}/labels", json={"name": name, "color": color}
                )
                existing[name] = created["id"]
        self.label_ids = existing
        return existing

    def label_ids_for(self, names):
        return [self.label_ids[name] for name in names if name in self.label_ids]

    def create_issue(self, defect):
        return self._call(
            "POST", f"/repos/{OWNER}/{REPO}/issues",
            json={
                "title": defect["title"],
                "body": defect["body"],
                "labels": self.label_ids_for(defect["labels"]),
            },
        )

    def comment(self, index, body):
        self._call("POST", f"/repos/{OWNER}/{REPO}/issues/{index}/comments", json={"body": body})

    def add_labels(self, index, labels):
        self._call(
            "POST", f"/repos/{OWNER}/{REPO}/issues/{index}/labels",
            json={"labels": self.label_ids_for(labels)},
        )

    def close(self, index):
        self._call("PATCH", f"/repos/{OWNER}/{REPO}/issues/{index}", json={"state": "closed"})


def main():
    base_url = BASE_URL
    if "--base-url" in sys.argv:
        base_url = sys.argv[sys.argv.index("--base-url") + 1]
    token = os.environ.get("GITEA_TOKEN")
    if not token:
        print("缺少环境变量 GITEA_TOKEN")
        return 2

    api = Gitea(base_url, token)
    api.ensure_repo()
    api.ensure_labels()

    created = []
    for defect in DEFECTS:
        issue = api.create_issue(defect)
        index = issue["number"]
        for comment, labels in LIFECYCLE[defect["bug_id"]]:
            api.comment(index, comment)
            api.add_labels(index, labels)
        api.close(index)
        created.append({
            "bug_id": defect["bug_id"],
            "issue_number": index,
            "title": defect["title"],
            "state": "closed",
            "url": f"{base_url.rstrip('/')}/{OWNER}/{REPO}/issues/{index}",
        })
        print(f"{defect['bug_id']} → issue #{index}（已关闭）")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    snapshot = api._call("GET", f"/repos/{OWNER}/{REPO}/issues?state=all")
    (OUT_DIR / "gitea-issues.json").write_text(
        json.dumps({"repo": f"{OWNER}/{REPO}", "issues": snapshot, "mapping": created},
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    lines = ["# 缺陷 issue 清单（自建 Gitea）", "",
             f"仓库：{base_url.rstrip('/')}/{OWNER}/{REPO}　缺陷数：{len(created)}（全部已关闭）", "",
             "| BUG 编号 | Issue | 标题 | 状态 |", "| --- | --- | --- | --- |"]
    for item in created:
        lines.append(f"| {item['bug_id']} | [#{item['issue_number']}]({item['url']}) | {item['title']} | closed |")
    (OUT_DIR / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("已导出：", OUT_DIR / "gitea-issues.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
