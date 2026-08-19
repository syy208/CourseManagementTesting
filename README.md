# CourseManagementTesting —— 在线课程管理系统软件测试实践

软件测试综合实验项目。以 Python Flask 开发的「在线课程管理系统」作为被测系统，围绕该系统完成
REST 接口单元测试、持续集成测试、Selenium Web 自动化测试与 JMeter Web 性能测试。

## 一、项目介绍

被测系统功能：**用户登录、课程查询、课程管理（新增）**。

对外接口：

| 方法 | 路径       | 说明                           |
|------|-----------|--------------------------------|
| POST | `/login`  | 用户登录认证（JSON / 表单）    |
| GET  | `/courses`| 课程查询（支持 `q`、`category`）|
| POST | `/course` | 新增课程（JSON / 表单）        |

测试账号：`admin` / `teacher` / `student`，密码均为 `123456`。

## 二、目录结构

```
CourseManagementTesting
├── app                      # 被测系统（Flask）
│   ├── __init__.py
│   ├── main.py              # 系统入口，包含全部路由
│   └── templates
│       ├── login.html       # 登录页
│       └── index.html       # 首页（查询 / 新增 / 列表）
├── tests                    # 测试代码
│   ├── conftest.py          # 公共夹具（自动启动被测系统）
│   ├── test_api.py          # REST 接口单元测试
│   └── test_web.py          # Selenium Web 自动化测试
├── performance
│   └── course_test.jmx      # JMeter 性能测试脚本
├── .github/workflows
│   └── test.yml             # GitHub Actions 持续集成配置
├── requirements.txt         # 依赖清单
├── pytest.ini               # pytest 配置
└── README.md
```

## 三、环境要求

- 操作系统：Windows 10/11
- Python：3.11
- 开发工具：PyCharm
- 浏览器：Google Chrome（Selenium 自动化测试用）
- 可选：Apache JMeter（性能测试用）

## 四、快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动被测系统（默认 http://127.0.0.1:5000）
python app/main.py
```

浏览器访问 <http://127.0.0.1:5000>，使用 `admin / 123456` 登录即可看到课程管理首页。

## 五、执行测试

> 接口测试与 Selenium 测试会在后台自动启动被测系统（端口 5001），无需手动先启动服务。

```bash
# REST 接口单元测试
pytest tests/test_api.py -v

# 生成 HTML 测试报告（保存在 report.html）
pytest tests/test_api.py -v --html=report.html --self-contained-html

# Selenium Web 自动化测试（需已安装 Chrome）
pytest tests/test_web.py -v

# 全部测试
pytest
```

Selenium 测试会在每个关键步骤自动保存截图到 `tests/screenshots/` 目录。

## 六、性能测试（JMeter）

1. 先启动被测系统：`python app/main.py`（端口 5000）。
2. 打开 JMeter，加载 `performance/course_test.jmx`。
3. 分别以 10、50、100 并发用户运行（命令行方式）：

```bash
jmeter -n -t performance/course_test.jmx -Jusers=10  -l result_10.jtl
jmeter -n -t performance/course_test.jmx -Jusers=50  -l result_50.jtl
jmeter -n -t performance/course_test.jmx -Jusers=100 -l result_100.jtl
```

分析指标：平均响应时间、吞吐量、错误率。

## 七、持续集成

推送到 GitHub 后，`.github/workflows/test.yml` 会自动执行：安装环境 → 执行 pytest → 输出测试结果。
可在仓库的 **Actions** 页面查看运行结果并下载 HTML 测试报告。

## 八、十四阶段对照

| 阶段 | 内容 | 对应文件 |
|------|------|----------|
| 1 | 建立实验项目 | 本仓库 |
| 2 | 创建源码结构 | 上述目录结构 |
| 3 | 开发被测系统 | `app/main.py`、`app/templates/` |
| 4 | 安装环境 | `requirements.txt` |
| 5 | REST 接口单元测试 | `tests/test_api.py` |
| 6 | 持续集成测试 | `.github/workflows/test.yml` |
| 7/9 | Selenium 自动化测试 | `tests/test_web.py` |
| 8 | 完善 Web 页面 | `app/templates/index.html` |
| 10 | Web 性能测试 | `performance/course_test.jmx` |
| 11 | 实验报告 | `docs/实验报告模板.md` |
| 12 | README | 本文件 |
| 13/14 | 提交与运行 | — |
