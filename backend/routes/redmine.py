"""Redmine 配置读取与任务抓取导入。"""
import json
import os
import re
import socket
import ssl
import time
import urllib.request

from flask import Blueprint, request, jsonify

from config import REDMINE_BASE, REDMINE_CONFIG_FILE, REDMINE_STATUS_MAP
from utils import strip_tags
from .auth import login_required

bp = Blueprint("redmine", __name__)

# 抓取参数：单次超时（含 TLS 握手）、超时/网络错误的重试次数
REDMINE_FETCH_TIMEOUT = 30
REDMINE_FETCH_RETRIES = 2


def _ssl_context(verify=True):
    """构造 SSL 上下文。verify=False 时跳过证书校验（兼容内网 CA / 代理）。"""
    if verify:
        try:
            ctx = ssl.create_default_context()
        except Exception:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    else:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    # 放宽加密套件安全级别，兼容老旧/内部服务器，提升握手成功率
    try:
        ctx.set_ciphers("DEFAULT:@SECLEVEL=1")
    except Exception:
        pass
    return ctx


def _build_request(url, cookie):
    req = urllib.request.Request(url)
    req.add_header("Cookie", cookie)
    req.add_header(
        "User-Agent",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    )
    return req


def _fetch_redmine_html(url, cookie):
    """抓取 Redmine issue 页面 HTML。

    内置超时重试与 SSL 兼容回退。成功返回 HTML 字符串；
    失败抛出 RuntimeError，message 为面向用户的中文提示。
    """
    last_err = None

    # 第一轮：默认（校验证书）上下文，带退避重试
    for attempt in range(REDMINE_FETCH_RETRIES + 1):
        try:
            opener = urllib.request.build_opener(
                urllib.request.HTTPSHandler(context=_ssl_context(True))
            )
            resp = opener.open(
                _build_request(url, cookie), timeout=REDMINE_FETCH_TIMEOUT
            )
            return resp.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, socket.timeout) as e:
            last_err = e
            if attempt < REDMINE_FETCH_RETRIES:
                time.sleep(1 + attempt)  # 退避 1s、2s
                continue
            break
        except ssl.SSLError as e:
            last_err = e
            break

    # 证书/握手类错误 -> 退一步：关闭证书校验再试一次（兼容内网 CA / 代理）
    # urllib 会把 ssl.SSLError 包进 URLError，需用 .reason 取出底层错误判断
    underlying = last_err
    if isinstance(last_err, urllib.error.URLError):
        underlying = getattr(last_err, "reason", last_err)
    if isinstance(underlying, ssl.SSLError):
        try:
            opener = urllib.request.build_opener(
                urllib.request.HTTPSHandler(context=_ssl_context(False))
            )
            resp = opener.open(
                _build_request(url, cookie), timeout=REDMINE_FETCH_TIMEOUT
            )
            return resp.read().decode("utf-8", errors="replace")
        except Exception:
            pass

    err = str(last_err)
    if "timed out" in err or "handshake" in err.lower() or isinstance(last_err, socket.timeout):
        raise RuntimeError(
            "抓取超时：服务器在 %d 秒内未完成 TLS 握手，可能是网络慢、需走代理或服务器繁忙，请稍后重试"
            % REDMINE_FETCH_TIMEOUT
        )
    if isinstance(last_err, ssl.SSLError):
        raise RuntimeError("SSL 证书校验失败，已尝试跳过校验仍失败，请检查 Redmine 地址或网络环境")
    raise RuntimeError("抓取失败: " + err)


def get_redmine_cookie():
    """从配置文件读取 cookie，回退到环境变量"""
    try:
        with open(REDMINE_CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            return cfg.get("cookie", "")
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return os.environ.get("REDMINE_COOKIE", "")


@bp.route("/api/import/redmine")
@login_required
def import_redmine():
    """从 Redmine 链接抓取任务信息，返回结构化数据供前端填充表单"""
    url = request.args.get("url", "").strip()
    if not url:
        return jsonify({"error": "请提供链接"}), 400

    # 支持 issue 编号或完整 URL
    m = re.search(r"issues/(\d+)", url)
    if m:
        issue_id = m.group(1)
        url = f"{REDMINE_BASE}/issues/{issue_id}"
    elif url.isdigit():
        issue_id = url
        url = f"{REDMINE_BASE}/issues/{issue_id}"
    else:
        return jsonify({"error": "无法识别的链接，请提供 Redmine issue 链接"}), 400

    redmine_cookie = get_redmine_cookie()
    if not redmine_cookie:
        return jsonify({"error": "未配置 Redmine Cookie，请到「设置」里填写"}), 200

    try:
        html = _fetch_redmine_html(url, redmine_cookie)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 200

    # 检查是否被重定向到 Redmine 登录页
    if "登录" in html and "password" in html.lower():
        return jsonify({"error": "Cookie 已失效，请到「设置」更新 Redmine Cookie"}), 200

    result = {"issue_id": issue_id, "source_url": url}

    # 提取标题：<h2>需求 #4238</h2> 后面跟 <h3>任务标题</h3>
    m_h2 = re.search(r"<h2[^>]*>(.*?)</h2>", html, re.S)
    if m_h2:
        h2_text = strip_tags(m_h2.group(1))
        result["tracker"] = h2_text.split("#")[0].strip() if "#" in h2_text else ""
    # 标题从 <title> 标签提取更可靠：需求 #4238: 标题内容 - Yanwen Project - Redmine
    m_title = re.search(r"<title>(.*?)</title>", html, re.S)
    if m_title:
        title_full = strip_tags(m_title.group(1))
        # 格式：tracker #id: subject - Yanwen Project - Redmine
        if ":" in title_full:
            result["title"] = title_full.split(":", 1)[1].split(" - ")[0].strip()
        else:
            result["title"] = title_full

    # 提取状态
    m_status = re.search(
        r'<div class="status attribute">.*?<div class="value">(.*?)</div>',
        html, re.S
    )
    if m_status:
        status_text = strip_tags(m_status.group(1))
        result["redmine_status"] = status_text
        result["status"] = REDMINE_STATUS_MAP.get(status_text, 1)

    # 提取描述
    m_desc = re.search(
        r'<div id="issue_description_wiki"[^>]*>(.*?)</div>',
        html, re.S
    )
    if m_desc:
        result["description"] = strip_tags(m_desc.group(1))

    # 提取指派给（可选）
    m_assignee = re.search(
        r'<div class="assigned-to attribute">.*?<div class="value">(.*?)</div>',
        html, re.S
    )
    if m_assignee:
        result["assignee"] = strip_tags(m_assignee.group(1))

    return jsonify(result)
