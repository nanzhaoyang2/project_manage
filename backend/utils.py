"""通用工具函数。"""
import re


def strip_tags(html_str):
    """去除 HTML 标签，保留文本和基本格式"""
    # 处理列表项
    text = re.sub(r"<li[^>]*>", "\n- ", html_str, flags=re.I)
    text = re.sub(r"</li>", "", text, flags=re.I)
    # 处理 div 和段落
    text = re.sub(r"<div[^>]*>", "\n", text, flags=re.I)
    text = re.sub(r"</div>", "", text, flags=re.I)
    text = re.sub(r"<p[^>]*>", "\n", text, flags=re.I)
    text = re.sub(r"</p>", "", text, flags=re.I)
    # 处理换行
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    # 移除其他标签
    text = re.sub(r"<[^>]+>", "", text)
    # 处理 HTML 实体
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"&#39;", "'", text)
    # 清理多余空行，保留单个空行
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
