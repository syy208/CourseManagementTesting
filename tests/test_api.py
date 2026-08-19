"""
REST 接口单元测试（第 5 阶段）

使用 pytest + requests 对被测系统接口进行测试：
    1. 正确登录测试（参数化）
    2. 错误密码 / 用户不存在测试（参数化）
    3. 课程查询测试（含关键字搜索、分类筛选）
    4. 新增课程测试（含输入异常校验）

运行方式：
    pytest tests/test_api.py -v
    pytest tests/test_api.py -v --html=report.html --self-contained-html
"""
import pytest
import requests

BASE_URL = "http://127.0.0.1:5001"


# ---------------------------------------------------------------------------
# 登录测试
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "username,password",
    [
        ("admin", "123456"),
        ("teacher", "123456"),
        ("student", "123456"),
    ],
)
def test_login_success(server, username, password):
    """正确用户名与密码登录成功。"""
    resp = requests.post(f"{BASE_URL}/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["username"] == username


@pytest.mark.parametrize(
    "username,password",
    [
        ("admin", "wrong"),      # 密码错误
        ("admin", ""),           # 密码为空
        ("nobody", "123456"),    # 用户不存在
    ],
)
def test_login_failed(server, username, password):
    """错误密码或不存在用户登录失败。"""
    resp = requests.post(f"{BASE_URL}/login", json={"username": username, "password": password})
    assert resp.status_code == 401
    assert resp.json()["success"] is False


# ---------------------------------------------------------------------------
# 课程查询测试
# ---------------------------------------------------------------------------
def test_query_all_courses(server):
    """查询全部课程。"""
    resp = requests.get(f"{BASE_URL}/courses")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] > 0
    assert isinstance(data["courses"], list)


@pytest.mark.parametrize("keyword", ["软件", "数据库", "大学英语"])
def test_search_courses_by_keyword(server, keyword):
    """按关键字搜索课程，结果应全部命中关键字。"""
    resp = requests.get(f"{BASE_URL}/courses", params={"q": keyword})
    assert resp.status_code == 200
    courses = resp.json()["courses"]
    assert len(courses) > 0
    for c in courses:
        assert keyword in c["name"] or keyword in c["teacher"]


def test_query_courses_by_category(server):
    """按分类筛选课程。"""
    resp = requests.get(f"{BASE_URL}/courses", params={"category": "专业必修"})
    assert resp.status_code == 200
    courses = resp.json()["courses"]
    assert len(courses) > 0
    for c in courses:
        assert c["category"] == "专业必修"


# ---------------------------------------------------------------------------
# 新增课程测试
# ---------------------------------------------------------------------------
def test_add_course_success(server):
    """新增课程成功，并能查询到。"""
    payload = {"name": "编译原理", "teacher": "钱老师", "category": "专业必修", "credits": 3}
    resp = requests.post(f"{BASE_URL}/course", json=payload)
    assert resp.status_code == 201
    assert resp.json()["success"] is True

    resp2 = requests.get(f"{BASE_URL}/courses", params={"q": "编译原理"})
    assert resp2.json()["total"] >= 1


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "teacher": "X", "category": "专业必修", "credits": 3},       # 名称为空
        {"name": "课程A", "teacher": "", "category": "专业必修", "credits": 3},   # 教师为空
        {"name": "课程B", "teacher": "X", "category": "非法分类", "credits": 3},  # 分类不合法
        {"name": "课程C", "teacher": "X", "category": "专业必修", "credits": -1}, # 学分为负数
    ],
)
def test_add_course_invalid(server, payload):
    """新增课程输入异常时返回 400。"""
    resp = requests.post(f"{BASE_URL}/course", json=payload)
    assert resp.status_code == 400
    assert resp.json()["success"] is False
