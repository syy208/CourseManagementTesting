"""
在线课程管理系统 —— 软件测试综合实验的被测系统（System Under Test）

对外提供的接口：
    POST /login    用户登录认证（支持 JSON 与表单两种提交方式）
    GET  /courses  课程查询（支持关键字搜索 q 与分类筛选 category）
    POST /course   新增课程（支持 JSON 与表单两种提交方式）

运行方式：
    python app/main.py    （默认监听 http://127.0.0.1:5000）
"""
import os

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "course-management-testing-secret")

# ---------------------------------------------------------------------------
# 模拟数据（实验用，实际项目可替换为数据库）
# ---------------------------------------------------------------------------
USERS = {
    "admin": "123456",
    "teacher": "123456",
    "student": "123456",
}

CATEGORIES = ["专业必修", "专业选修", "公共必修", "公共选修"]

COURSES = [
    {"id": 1, "name": "软件测试", "teacher": "李老师", "category": "专业必修", "credits": 3},
    {"id": 2, "name": "数据库原理", "teacher": "王老师", "category": "专业必修", "credits": 4},
    {"id": 3, "name": "操作系统", "teacher": "赵老师", "category": "专业必修", "credits": 4},
    {"id": 4, "name": "计算机网络", "teacher": "孙老师", "category": "专业必修", "credits": 3},
    {"id": 5, "name": "人工智能导论", "teacher": "周老师", "category": "专业选修", "credits": 2},
    {"id": 6, "name": "高等数学", "teacher": "吴老师", "category": "公共必修", "credits": 5},
    {"id": 7, "name": "大学英语", "teacher": "郑老师", "category": "公共必修", "credits": 4},
    {"id": 8, "name": "音乐鉴赏", "teacher": "陈老师", "category": "公共选修", "credits": 2},
]

_next_id = 9


# ---------------------------------------------------------------------------
# 页面路由
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    if session.get("username"):
        return redirect(url_for("index"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    # 兼容 JSON（接口测试）与表单（Web 页面）两种提交方式
    if request.is_json:
        username = (request.json.get("username") or "").strip()
        password = request.json.get("password") or ""
    else:
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

    if USERS.get(username) != password:
        if request.is_json:
            return jsonify({"success": False, "message": "用户名或密码错误"}), 401
        return render_template("login.html", error="用户名或密码错误"), 401

    session["username"] = username
    if request.is_json:
        return jsonify({"success": True, "message": "登录成功", "username": username})
    return redirect(url_for("index"))


@app.route("/index")
def index():
    if not session.get("username"):
        return redirect(url_for("login"))

    keyword = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()

    courses = _filter_courses(keyword, category)

    return render_template(
        "index.html",
        username=session["username"],
        categories=CATEGORIES,
        courses=courses,
        keyword=keyword,
        category=category,
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# 接口路由（REST 风格，供单元测试 / 性能测试调用）
# ---------------------------------------------------------------------------
@app.route("/courses", methods=["GET"])
def get_courses():
    keyword = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()

    courses = _filter_courses(keyword, category)
    return jsonify({"courses": courses, "total": len(courses)})


@app.route("/course", methods=["POST"])
def add_course():
    if request.is_json:
        data = request.json
    else:
        data = request.form

    name = (data.get("name") or "").strip()
    teacher = (data.get("teacher") or "").strip()
    category = (data.get("category") or "").strip()
    credits = data.get("credits")

    # 输入异常校验
    if not name:
        return _add_fail("课程名称不能为空", 400)
    if not teacher:
        return _add_fail("授课教师不能为空", 400)
    if category not in CATEGORIES:
        return _add_fail("课程分类不合法", 400)
    try:
        credits = int(credits)
    except (TypeError, ValueError):
        credits = 0
    if credits <= 0:
        return _add_fail("学分必须为正整数", 400)

    global _next_id
    course = {
        "id": _next_id,
        "name": name,
        "teacher": teacher,
        "category": category,
        "credits": credits,
    }
    _next_id += 1
    COURSES.append(course)

    if request.is_json:
        return jsonify({"success": True, "message": "添加成功", "course": course}), 201
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------
def _filter_courses(keyword, category):
    courses = COURSES
    if keyword:
        courses = [c for c in courses if keyword in c["name"] or keyword in c["teacher"]]
    if category:
        courses = [c for c in courses if c["category"] == category]
    return courses


def _add_fail(message, status):
    """新增课程失败时，根据提交方式返回 JSON 或渲染页面。"""
    if request.is_json:
        return jsonify({"success": False, "message": message}), status
    return render_template(
        "index.html",
        username=session.get("username"),
        categories=CATEGORIES,
        courses=COURSES,
        keyword="",
        category="",
        error=message,
    ), status


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
