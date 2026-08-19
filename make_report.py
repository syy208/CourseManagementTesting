#!/usr/bin/env python3
"""
生成纯静态 HTML 测试报告（不依赖 JavaScript，任何浏览器双击打开都能完整显示）。

相比 pytest-html 4.x（用例列表靠 JS 渲染、且已移除饼图），本脚本生成：
    - 彩色环形饼图（CSS conic-gradient，纯静态）
    - 通过率百分比
    - 统计数字（总计 / 通过 / 失败 / 错误 / 跳过）
    - 用例列表表格

用法（在项目根目录）：
    venv\\Scripts\\python.exe make_report.py                 # 跑接口测试并生成 report.html
    venv\\Scripts\\python.exe make_report.py tests/test_web.py  # 可选：指定其它测试文件
"""
import html
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
JUNIT_XML = ROOT / ".pytest_result.xml"
REPORT_HTML = ROOT / "report.html"

STATUS_LABEL = {
    "passed": "Passed",
    "failed": "Failed",
    "error": "Error",
    "skipped": "Skipped",
}
STATUS_COLOR = {
    "passed": "#27ae60",
    "failed": "#e74c3c",
    "error": "#e67e22",
    "skipped": "#f1c40f",
}
STATUS_ORDER = ["passed", "failed", "error", "skipped"]

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: "Segoe UI", "Microsoft YaHei", Arial, sans-serif;
  background: #f5f6f8;
  color: #2c3e50;
  padding: 24px;
}
.container { max-width: 900px; margin: 0 auto; }
.header {
  background: linear-gradient(135deg, #2c3e50, #3498db);
  color: #fff;
  padding: 26px 32px;
  border-radius: 12px;
  margin-bottom: 24px;
}
.header h1 { font-size: 22px; margin-bottom: 6px; }
.header p { font-size: 13px; opacity: 0.85; }
.summary-card {
  background: #fff;
  border-radius: 12px;
  padding: 28px 32px;
  margin-bottom: 24px;
  display: flex;
  gap: 32px;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.donut {
  width: 160px; height: 160px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.donut .hole {
  width: 108px; height: 108px; border-radius: 50%;
  background: #fff;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}
.donut .hole .pct { font-size: 26px; font-weight: 700; color: #27ae60; }
.donut .hole .label { font-size: 12px; color: #999; margin-top: 2px; }
.stats { flex: 1; display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.stat {
  background: #f8fafc;
  border-radius: 8px;
  padding: 14px;
  text-align: center;
}
.stat .num { font-size: 24px; font-weight: 700; }
.stat .cap { font-size: 12px; color: #888; margin-top: 2px; }
.legend { display: flex; flex-wrap: wrap; gap: 16px; margin-top: 18px; }
.legend-item { display: flex; align-items: center; gap: 6px; font-size: 13px; color: #555; }
.dot { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
.table-card {
  background: #fff;
  border-radius: 12px;
  padding: 24px 32px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.table-card h2 { font-size: 16px; margin-bottom: 16px; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid #eef1f5; }
th { background: #f8fafc; color: #666; font-weight: 600; }
.badge { color: #fff; padding: 3px 10px; border-radius: 12px; font-size: 12px; }
.mono { font-family: Consolas, Menlo, monospace; font-size: 13px; }
.footer { text-align: center; color: #aaa; font-size: 12px; margin-top: 20px; }
"""


def run_pytest(test_target):
    print(f"正在运行测试：{test_target} ...\n")
    subprocess.run(
        [sys.executable, "-m", "pytest", test_target, "--junitxml", str(JUNIT_XML), "-q"],
        cwd=str(ROOT),
    )


def decode_unicode(s):
    """把 pytest junitxml 里的 \\uXXXX 转义还原为真实字符（如中文）。"""
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)


def collect_results():
    tree = ET.parse(JUNIT_XML)
    root = tree.getroot()
    # pytest 生成的 junitxml 顶层是 <testsuites>，统计属性在内部的 <testsuite> 上
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    if suite is None:
        suite = root

    total = int(suite.get("tests", "0"))
    failures = int(suite.get("failures", "0"))
    errors = int(suite.get("errors", "0"))
    skipped = int(suite.get("skipped", "0"))
    elapsed = float(suite.get("time", "0.0"))

    tests = []
    for tc in suite.iter("testcase"):
        name = decode_unicode(tc.get("name", ""))
        duration = tc.get("time", "0")
        if tc.find("failure") is not None:
            status = "failed"
        elif tc.find("error") is not None:
            status = "error"
        elif tc.find("skipped") is not None:
            status = "skipped"
        else:
            status = "passed"
        tests.append({"name": name, "status": status, "duration": duration})

    order = {"failed": 0, "error": 1, "passed": 2, "skipped": 3}
    tests.sort(key=lambda t: (order.get(t["status"], 9), t["name"]))

    return {
        "total": total,
        "passed": total - failures - errors - skipped,
        "failed": failures,
        "error": errors,
        "skipped": skipped,
        "elapsed": elapsed,
        "tests": tests,
    }


def build_conic(data):
    total = data["total"] or 1
    stops, acc = [], 0.0
    for status in STATUS_ORDER:
        count = data[status]
        if count <= 0:
            continue
        pct = count / total * 100
        stops.append(f"{STATUS_COLOR[status]} {acc:.2f}% {acc + pct:.2f}%")
        acc += pct
    if not stops:
        stops = ["#e0e0e0 0% 100%"]
    return "conic-gradient(" + ", ".join(stops) + ")"


def build_legend(data):
    items = []
    for status in STATUS_ORDER:
        count = data[status]
        if count <= 0:
            continue
        items.append(
            f'<div class="legend-item"><span class="dot" style="background:{STATUS_COLOR[status]}"></span>'
            f'{STATUS_LABEL[status]}：{count}</div>'
        )
    return "".join(items)


def build_stats(data):
    stats = [
        ("总计", data["total"], "#2c3e50"),
        ("通过", data["passed"], "#27ae60"),
        ("失败", data["failed"], "#e74c3c"),
        ("错误", data["error"], "#e67e22"),
        ("跳过", data["skipped"], "#f1c40f"),
    ]
    cells = "".join(
        f'<div class="stat"><div class="num" style="color:{color}">{num}</div>'
        f'<div class="cap">{cap}</div></div>'
        for cap, num, color in stats
    )
    return cells


def build_rows(data):
    rows = []
    for t in data["tests"]:
        color = STATUS_COLOR[t["status"]]
        label = STATUS_LABEL[t["status"]]
        rows.append(
            f'<tr><td><span class="badge" style="background:{color}">{label}</span></td>'
            f'<td class="mono">{html.escape(t["name"])}</td>'
            f'<td>{t["duration"]}s</td></tr>'
        )
    return "\n".join(rows)


def build_html(data):
    passed = data["passed"]
    total = data["total"]
    pct = round(passed / total * 100, 1) if total else 0.0
    conic = build_conic(data)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>接口测试报告 - 在线课程管理系统</title>
<style>
{CSS}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>在线课程管理系统 · 接口测试报告</h1>
    <p>Course Management System — REST API Test Report &nbsp;|&nbsp; 生成时间：{now}</p>
  </div>

  <div class="summary-card">
    <div class="donut" style="background: {conic};">
      <div class="hole">
        <div class="pct">{pct}%</div>
        <div class="label">通过率</div>
      </div>
    </div>
    <div>
      <div class="stats">{build_stats(data)}</div>
      <div class="legend">{build_legend(data)}</div>
    </div>
  </div>

  <div class="table-card">
    <h2>测试用例（共 {total} 个）</h2>
    <table>
      <thead>
        <tr><th style="width:110px">结果</th><th>测试用例</th><th style="width:100px">耗时</th></tr>
      </thead>
      <tbody>
{build_rows(data)}
      </tbody>
    </table>
  </div>

  <div class="footer">Generated by make_report.py</div>
</div>
</body>
</html>"""


def main():
    test_target = sys.argv[1] if len(sys.argv) > 1 else "tests/test_api.py"
    run_pytest(test_target)

    if not JUNIT_XML.exists():
        print("未生成测试结果文件，请检查 pytest 是否正常运行。")
        sys.exit(1)

    data = collect_results()
    REPORT_HTML.write_text(build_html(data), encoding="utf-8")

    print("\n已生成静态测试报告：" + str(REPORT_HTML))
    print(
        f"总计 {data['total']} 个用例：通过 {data['passed']}，失败 {data['failed']}，"
        f"错误 {data['error']}，跳过 {data['skipped']}，耗时 {data['elapsed']:.2f}s"
    )


if __name__ == "__main__":
    main()
