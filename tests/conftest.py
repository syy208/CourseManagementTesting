"""pytest 公共夹具：自动启动被测 Flask 系统，供接口测试与 Web 自动化测试使用。"""
import sys
import threading
import time
from pathlib import Path

import pytest

# 保证可从项目根目录导入 app 包
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from werkzeug.serving import make_server  # noqa: E402

from app.main import app  # noqa: E402

TEST_HOST = "127.0.0.1"
TEST_PORT = 5001
BASE_URL = f"http://{TEST_HOST}:{TEST_PORT}"


@pytest.fixture(scope="session")
def server():
    """在后台线程启动被测系统，测试结束后自动关闭。

    使用独立端口 5001，避免与手动启动的开发服务器（5000）冲突。
    """
    httpd = make_server(TEST_HOST, TEST_PORT, app)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    time.sleep(1)  # 等待服务就绪
    yield BASE_URL
    httpd.shutdown()
    thread.join(timeout=5)
