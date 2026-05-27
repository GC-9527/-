"""
洛克王国:世界 百事通 - Web UI 后端
Flask 提供 REST API + 静态页面服务
"""
import sys
from pathlib import Path
import time
from datetime import datetime

# 确保项目根目录在路径中
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from flask import Flask, render_template, request, jsonify

from llm.wiki_engine import LLMWiki
from llm.chat_engine import LLMWikiChatEngine

app = Flask(__name__)


# ==================== 日志函数 ====================
def log_info(msg, *args):
    """信息日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [INFO] {msg}", *args)


def log_warn(msg, *args):
    """警告日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [WARN] {msg}", *args)


def log_error(msg, *args):
    """错误日志"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [ERROR] {msg}", *args)


def log_request(endpoint):
    """请求日志装饰器"""
    def decorator(f):
        def wrapped(*args, **kwargs):
            log_info(f"────────────────────────────────────────")
            log_info(f"收到请求: {endpoint}")
            log_info(f"请求方法: {request.method}")
            return f(*args, **kwargs)
        return wrapped
    return decorator


# 全局初始化一次
log_info("正在初始化 LLM Wiki 引擎...")
start_init = time.time()
wiki_engine = LLMWiki()
wiki_engine.load_data()
chat_engine = LLMWikiChatEngine(wiki_engine)
end_init = time.time()
log_info(f"初始化完成！耗时: {int((end_init - start_init) * 1000)}ms")


@app.route("/")
def index():
    """主页面"""
    log_info("加载首页")
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    """聊天API - 接收用户消息，返回LLM回答"""
    data = request.get_json()
    user_message = data.get("message", "").strip()

    log_info("端点: /api/chat (智能问答模式)")
    log_info(f"用户输入: '{user_message}'")

    if not user_message:
        log_warn("用户输入为空，返回提示")
        return jsonify({"reply": "请输入您的问题。", "mode": "error"})

    start_time = time.time()
    try:
        log_info("调用 chat_engine.answer() 处理...")
        reply = chat_engine.answer(user_message)
        elapsed = int((time.time() - start_time) * 1000)
        log_info(f"处理成功！耗时: {elapsed}ms")
        log_info(f"回复长度: {len(reply)} 字符")
        log_info("返回响应...")
        return jsonify({"reply": reply, "mode": "chat"})
    except Exception as e:
        log_error(f"查询异常: {str(e)}")
        import traceback
        log_error(f"堆栈:\n{traceback.format_exc()}")
        return jsonify({"reply": f"查询出错: {str(e)}", "mode": "error"})


@app.route("/api/direct", methods=["POST"])
def direct():
    """直接查询API - 不需要LLM，直接返回结构化数据"""
    data = request.get_json()
    user_message = data.get("message", "").strip()

    log_info("端点: /api/direct (直接查询模式)")
    log_info(f"用户输入: '{user_message}'")

    if not user_message:
        log_warn("用户输入为空，返回提示")
        return jsonify({"reply": "请输入查询内容。", "mode": "error"})

    start_time = time.time()
    try:
        log_info("调用 chat_engine.direct_query() 处理...")
        reply = chat_engine.direct_query(user_message)
        elapsed = int((time.time() - start_time) * 1000)
        log_info(f"处理成功！耗时: {elapsed}ms")
        log_info(f"回复长度: {len(reply)} 字符")
        log_info("返回响应...")
        return jsonify({"reply": reply, "mode": "direct"})
    except Exception as e:
        log_error(f"查询异常: {str(e)}")
        import traceback
        log_error(f"堆栈:\n{traceback.format_exc()}")
        return jsonify({"reply": f"查询出错: {str(e)}", "mode": "error"})


@app.route("/api/stats", methods=["GET"])
def stats():
    """获取数据统计信息"""
    log_info("端点: /api/stats")
    try:
        stats = wiki_engine.get_full_statistics()
        log_info(f"返回统计数据: {stats}")
        return jsonify(stats)
    except Exception as e:
        log_error(f"获取统计失败: {str(e)}")
        return jsonify({"error": str(e)})


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  洛克王国:世界 百事通 - Web UI")
    print("  打开浏览器访问: http://127.0.0.1:5000")
    print("=" * 60 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=False)