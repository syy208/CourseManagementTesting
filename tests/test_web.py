"""
Selenium Web 自动化测试（第 7、9 阶段）

测试流程覆盖超过 10 个动作：
    打开系统 → 输入用户名 → 输入密码 → 点击登录 → 验证首页
    → 输入搜索关键字 → 点击搜索 → 验证结果 → 选择下拉分类 → 再次搜索
    → 输入课程名称 → 输入教师 → 选择分类 → 输入学分 → 点击新增 → 验证新增结果
并在每个关键步骤保存测试截图到 tests/screenshots/ 目录。

运行方式（需先安装 Google Chrome 浏览器）：
    pytest tests/test_web.py -v
"""
import os

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

BASE_URL = "http://127.0.0.1:5001"
SCREENSHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")

# 本地 chromedriver 查找路径：优先使用手动下载的驱动，避免依赖 Selenium Manager 联网下载
_LOCAL_CHROMEDRIVER = [
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "chromedriver.exe"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "chromedriver.exe"),
]


@pytest.fixture(scope="module")
def browser():
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)

    options = webdriver.ChromeOptions()
    options.add_argument("--window-size=1280,800")
    options.add_argument("--disable-gpu")
    if os.environ.get("HEADLESS", "0") == "1":
        options.add_argument("--headless=new")

    service = None
    for path in _LOCAL_CHROMEDRIVER:
        if os.path.exists(path):
            service = ChromeService(path)
            break

    try:
        if service:
            driver = webdriver.Chrome(service=service, options=options)
        else:
            driver = webdriver.Chrome(options=options)
    except Exception as exc:  # Chrome / ChromeDriver 未就绪时跳过，避免影响接口测试
        pytest.skip(f"Chrome / ChromeDriver 不可用，跳过 Selenium 测试：{exc}")

    driver.implicitly_wait(10)
    yield driver
    driver.quit()


def _shot(driver, name):
    """保存截图到 tests/screenshots/ 目录。"""
    path = os.path.join(SCREENSHOT_DIR, f"{name}.png")
    driver.save_screenshot(path)
    return path


def test_full_login_search_add_flow(server, browser):
    driver = browser
    wait = WebDriverWait(driver, 10)

    # 1. 打开系统登录页
    driver.get(f"{BASE_URL}/login")
    _shot(driver, "01_login_page")

    # 2. 输入用户名
    username = driver.find_element(By.NAME, "username")
    username.clear()
    username.send_keys("admin")

    # 3. 输入密码
    password = driver.find_element(By.NAME, "password")
    password.clear()
    password.send_keys("123456")
    _shot(driver, "02_input_credentials")

    # 4. 点击登录按钮
    driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()

    # 5. 验证进入首页
    wait.until(EC.presence_of_element_located((By.ID, "search-form")))
    assert "admin" in driver.find_element(By.ID, "username").text
    _shot(driver, "03_index_after_login")

    # 6. 输入搜索关键字
    search_input = driver.find_element(By.CSS_SELECTOR, "#search-form input[name=q]")
    search_input.clear()
    search_input.send_keys("软件")

    # 7. 点击搜索按钮
    driver.find_element(By.CSS_SELECTOR, "#search-form button[type=submit]").click()
    wait.until(EC.presence_of_element_located((By.ID, "course-table")))

    # 8. 验证搜索结果
    table_text = driver.find_element(By.ID, "course-table").text
    assert "软件测试" in table_text
    _shot(driver, "04_search_result")

    # 9. 使用下拉选择框筛选分类
    category_select = Select(driver.find_element(By.CSS_SELECTOR, "#search-form select[name=category]"))
    category_select.select_by_visible_text("专业必修")

    # 10. 再次点击搜索
    driver.find_element(By.CSS_SELECTOR, "#search-form button[type=submit]").click()
    wait.until(EC.presence_of_element_located((By.ID, "course-table")))
    _shot(driver, "05_category_filter")

    # 11. 输入课程名称（新增课程）
    driver.find_element(By.CSS_SELECTOR, "#add-form input[name=name]").send_keys("软件测试综合实验")

    # 12. 输入授课教师
    driver.find_element(By.CSS_SELECTOR, "#add-form input[name=teacher]").send_keys("测试老师")

    # 13. 选择课程分类（下拉框）
    Select(driver.find_element(By.CSS_SELECTOR, "#add-form select[name=category]")).select_by_visible_text("专业选修")

    # 14. 输入学分
    driver.find_element(By.CSS_SELECTOR, "#add-form input[name=credits]").send_keys("3")

    # 15. 点击新增课程按钮
    driver.find_element(By.CSS_SELECTOR, "#add-form button[type=submit]").click()
    wait.until(EC.presence_of_element_located((By.ID, "course-table")))
    _shot(driver, "06_after_add_course")

    # 16. 验证新增课程出现在列表中
    search_input = driver.find_element(By.CSS_SELECTOR, "#search-form input[name=q]")
    search_input.clear()
    search_input.send_keys("软件测试综合实验")
    driver.find_element(By.CSS_SELECTOR, "#search-form button[type=submit]").click()
    wait.until(EC.presence_of_element_located((By.ID, "course-table")))
    table_text = driver.find_element(By.ID, "course-table").text
    assert "软件测试综合实验" in table_text
    assert "测试老师" in table_text
    _shot(driver, "07_verify_added_course")
