import requests
import json
import time
import sys
import os
import re
import settings

# ================= 配置区 =================
# 默认智能体 ID（可在设置里分别配置抖音/小红书）
DEFAULT_BOT_ID = "7618495024817045542"
# ==========================================

LAST_ERROR = ""


def _set_last_error(msg: str):
    global LAST_ERROR
    LAST_ERROR = (msg or "").strip()

def _configure_tls_ca_bundle():
    try:
        import certifi

        ca = certifi.where()
        if isinstance(ca, str) and ca and os.path.exists(ca):
            os.environ.setdefault("REQUESTS_CA_BUNDLE", ca)
            os.environ.setdefault("SSL_CERT_FILE", ca)
            os.environ.setdefault("CURL_CA_BUNDLE", ca)
            return ca
    except Exception:
        pass

    candidates = []
    try:
        exe_dir = os.path.dirname(sys.executable)
        candidates.append(os.path.join(exe_dir, "_internal", "certifi", "cacert.pem"))
        candidates.append(os.path.join(exe_dir, "certifi", "cacert.pem"))
    except Exception:
        pass

    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        candidates.append(os.path.join(base_dir, "_internal", "certifi", "cacert.pem"))
        candidates.append(os.path.join(base_dir, "certifi", "cacert.pem"))
    except Exception:
        pass

    for ca in candidates:
        try:
            if ca and os.path.exists(ca):
                os.environ.setdefault("REQUESTS_CA_BUNDLE", ca)
                os.environ.setdefault("SSL_CERT_FILE", ca)
                os.environ.setdefault("CURL_CA_BUNDLE", ca)
                return ca
        except Exception:
            continue

    return None


CA_BUNDLE = _configure_tls_ca_bundle()

def _retry_request(method, url, **kwargs):
    # Bypass system proxy for Coze API calls
    kwargs.setdefault('proxies', {"http": None, "https": None})
    for attempt in range(4):
        try:
            return method(url, **kwargs)
        except Exception as e:
            msg = str(e)
            if attempt < 3 and ("ssl" in msg.lower() or "eof" in msg.lower() or "connection" in msg.lower()):
                time.sleep(2 ** attempt)
                continue
            raise

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

def call_coze_bot(query, coze_api_token=None, bot_id=None, file_ids=None):
    """
    调用 AI API 与您的智能体进行对话
    这里使用的是 API v3 版本的接口
    """
    token = (coze_api_token or settings.get_coze_token() or "").strip()
    if not token:
        _set_last_error("未配置AI服务密钥")
        print("错误：未配置AI服务密钥。请在设置中填写，或设置环境变量 AI_TOKEN/API_TOKEN。")
        return None

    # 1. 基础配置
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    print("正在联系AI服务，请稍候...")
    
    try:
        # 2. 发起对话请求 (Chat API v3)
        chat_url = "https://api.coze.cn/v3/chat"
        bid = (bot_id or "").strip()
        if not bid:
            bid = settings.get_coze_bot_id("default") or DEFAULT_BOT_ID
        message = {"role": "user"}
        if file_ids:
            if isinstance(file_ids, str):
                file_ids = [file_ids]
            content = [{"type": "text", "text": query}]
            for fid in file_ids:
                if isinstance(fid, dict):
                    fid = fid.get("file_id") or fid.get("id")
                if not isinstance(fid, str):
                    fid = str(fid)
                fid = fid.strip()
                if not fid:
                    continue
                content.append({"type": "image", "file_id": fid})
            message["content_type"] = "object_string"
            message["content"] = json.dumps(content, ensure_ascii=False)
        else:
            message["content"] = query
            message["content_type"] = "text"

        payload = {
            "bot_id": bid,
            "user_id": "trae_local_user", # 模拟一个用户ID
            "stream": False,
            "auto_save_history": True,
            "additional_messages": [message]
        }
        
        response = _retry_request(requests.post,chat_url, headers=headers, json=payload, timeout=30, verify=CA_BUNDLE or True)
        
        if response.status_code != 200:
            _set_last_error(f"HTTP {response.status_code}: {response.text[:400]}")
            print(f"请求失败: HTTP {response.status_code}")
            print(response.text)
            return None
            
        result = response.json()
        
        if result.get("code") != 0:
            _set_last_error(str(result.get("msg") or "API返回错误"))
            print(f"API返回错误: {result.get('msg')}")
            return None
            
        chat_id = result.get("data", {}).get("id")
        conversation_id = result.get("data", {}).get("conversation_id")
        
        if not chat_id:
            _set_last_error("无法获取 chat_id")
            print("无法获取 chat_id")
            return None
            
        print("请求已发送，智能体正在思考中...")
        
        # 3. 轮询获取对话结果 (因为是异步处理)
        # API v3 需要轮询 Retrieve chat 接口查看状态
        poll_url = f"https://api.coze.cn/v3/chat/retrieve?chat_id={chat_id}&conversation_id={conversation_id}"
        
        max_retries = 400  # 支持最长 800 秒的异步任务
        for i in range(max_retries):
            time.sleep(2)
            sys.stdout.write(".")
            sys.stdout.flush()
            
            try:
                poll_resp = _retry_request(requests.get,poll_url, headers=headers, timeout=10, verify=CA_BUNDLE or True)
            except Exception as e:
                # 忽略偶尔的网络波动，继续轮询
                continue
                
            if poll_resp.status_code == 200:
                poll_data = poll_resp.json().get("data", {})
                status = poll_data.get("status")
                
                if status == "completed":
                    print("\n智能体回复完毕，正在拉取消息...")
                    break
                elif status in ["failed", "canceled", "requires_action"]:
                    _set_last_error(f"对话异常中断，状态: {status}")
                    print(f"\n对话异常中断，状态: {status}")
                    return None
            else:
                _set_last_error(f"轮询失败: HTTP {poll_resp.status_code}")
                print(f"\n轮询失败: HTTP {poll_resp.status_code}")
                return None
                
        # 4. 拉取具体的回复内容
        msg_url = f"https://api.coze.cn/v3/chat/message/list?chat_id={chat_id}&conversation_id={conversation_id}"
        msg_resp = _retry_request(requests.get,msg_url, headers=headers, timeout=30, verify=CA_BUNDLE or True)
        
        if msg_resp.status_code == 200:
            messages = msg_resp.json().get("data", [])
            # 找到智能体(assistant)的最新回复，且类型为 answer
            for msg in messages:
                if msg.get("role") == "assistant" and msg.get("type") == "answer":
                    _set_last_error("")
                    return msg.get("content")
        _set_last_error("未能找到智能体的有效回复文本")
        return None
        
    except Exception as e:
        _set_last_error(str(e))
        print(f"\n发生异常: {str(e)}")
        return None


def upload_file(file_path: str, *, coze_api_token: str = ""):
    token = (coze_api_token or settings.get_coze_token() or "").strip()
    if not token:
        _set_last_error("未配置AI服务密钥")
        return {"ok": False, "error": "未配置AI服务密钥"}
    fp = (file_path or "").strip()
    if not fp or not os.path.exists(fp):
        _set_last_error("文件不存在")
        return {"ok": False, "error": "文件不存在"}

    url = "https://api.coze.cn/v1/files/upload"
    headers = {"Authorization": f"Bearer {token}"}
    try:
        ext = os.path.splitext(fp)[1].lower()
        safe_name = "upload" + (ext if ext and len(ext) <= 8 else ".bin")
        mime = "application/octet-stream"
        if ext in (".jpg", ".jpeg"):
            mime = "image/jpeg"
        elif ext == ".png":
            mime = "image/png"
        elif ext == ".webp":
            mime = "image/webp"
        elif ext == ".gif":
            mime = "image/gif"
        with open(fp, "rb") as f:
            resp = requests.post(
                url,
                headers=headers,
                files={"file": (safe_name, f, mime)},
                timeout=90,
                verify=CA_BUNDLE or True,
                proxies={"http": None, "https": None},
            )
        if resp.status_code != 200:
            _set_last_error(f"上传失败: HTTP {resp.status_code}")
            return {"ok": False, "error": f"上传失败: HTTP {resp.status_code}", "raw": resp.text[:800]}
        data = resp.json()
        fid = (data.get("data", {}) or {}).get("id")
        if not fid:
            fid = data.get("id")  # try top level just in case
        if isinstance(fid, str) and fid.strip():
            _set_last_error("")
            return {"ok": True, "file_id": fid.strip()}
        _set_last_error("上传成功但未返回文件ID")
        return {"ok": False, "error": "上传成功但未返回文件ID", "raw": str(data)[:800]}
    except Exception as e:
        _set_last_error(str(e))
        return {"ok": False, "error": str(e)}


def run_workflow(workflow_id: str, parameters: dict, *, coze_api_token: str = ""):
    token = (coze_api_token or settings.get_coze_token() or "").strip()
    if not token:
        _set_last_error("未配置AI服务密钥")
        return {"ok": False, "error": "未配置AI服务密钥"}
    wid = (workflow_id or "").strip()
    if not wid:
        _set_last_error("未配置AI工作流ID")
        return {"ok": False, "error": "未配置AI工作流ID"}

    url = "https://api.coze.cn/v1/workflow/run"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {"workflow_id": wid, "parameters": parameters or {}, "is_async": False}
    try:
        resp = requests.post(url, headers=headers, data=json.dumps(payload, ensure_ascii=False), timeout=120, verify=CA_BUNDLE or True, proxies={"http": None, "https": None})
        if resp.status_code != 200:
            _set_last_error(f"请求失败: HTTP {resp.status_code}")
            return {"ok": False, "error": f"请求失败: HTTP {resp.status_code}", "raw": resp.text[:800]}
        data = resp.json()
        if isinstance(data, dict) and data.get("code") not in (None, 0):
            _set_last_error(str(data.get("msg") or "工作流执行失败"))
            return {"ok": False, "error": str(data.get("msg") or "工作流执行失败"), "raw": str(data)[:800]}
        _set_last_error("")
        return {"ok": True, "data": data}
    except Exception as e:
        _set_last_error(str(e))
        return {"ok": False, "error": str(e)}

def clean_filename(text):
    """清理文件名中的非法字符"""
    return re.sub(r'[\\/*?:"<>|\n\r]', "", text)[:30]

import datetime

def get_storage_path():
    """获取按月、周分类的存储路径"""
    now = datetime.datetime.now()
    year_month = now.strftime("%Y年%m月")
    
    # 计算当前是本月的第几周
    # 获取本月第一天
    first_day = now.replace(day=1)
    # 计算当前日期是本月的第几天
    dom = now.day
    # 计算本月第一天是星期几 (0-6, 0是星期一)
    first_day_weekday = first_day.weekday()
    # 加上第一天之前的偏移量，除以7向上取整
    week_of_month = (dom + first_day_weekday - 1) // 7 + 1
    
    week_folder = f"第{week_of_month}周"
    
    save_dir = os.path.join(settings.get_content_root(), year_month, week_folder)
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
        
    return save_dir

def save_result(content, *, saved: bool = True, platform: str = "", business: str = "", source_url: str = "", title: str = "", ok: bool = True, original_text: str = ""):
    """保存结果到本地"""
    save_dir = get_storage_path() if saved else settings.get_unsaved_root()

    # 尝试从内容中提取一个标题作为文件名
    lines = content.split('\n')
    t = title.strip() if isinstance(title, str) else ""
    if not t:
        t = "AI改写文案"
    for line in lines:
        if line.strip() and not line.startswith('#') and not line.startswith('*'):
            t = line.strip()
            break

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    prefix = "已保存" if saved else "未保存"
    biz = (business or "").strip() or "不植入"
    plat = (platform or "").strip() or "未知"
    status_str = "成功" if ok else "失败"
    filename = f"{timestamp}_{prefix}_{status_str}_{plat}_{biz}_{clean_filename(t)}.txt"
    filepath = os.path.join(save_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"创建时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        if source_url:
            f.write(f"来源: {source_url}\n")
        f.write(f"平台: {plat}\n")
        f.write(f"业务: {biz}\n")
        f.write(f"保存: {'是' if saved else '否'}\n")
        f.write(f"状态: {status_str}\n")
        f.write("-" * 20 + "\n")
        f.write(content)
        if original_text and original_text.strip():
            f.write("\n\n" + "-" * 20 + "\n")
            f.write("【原始提取内容】\n")
            f.write(original_text.strip())

    print(f"\n结果已保存至: {filepath}")

if __name__ == "__main__":
    print("="*40)
    print("AI服务直连工具")
    print("="*40)
    
    while True:
        try:
            user_input = input("\n👉 请输入抖音/小红书链接(支持直接粘贴分享口令)，或输入 q 退出: \n> ")
            if user_input.lower() in ['q', 'quit', 'exit']:
                print("再见！")
                break
                
            if not user_input.strip():
                continue
                
            # 自动提取口令中的 URL
            url_match = re.search(r'(https?://[^\s]+)', user_input)
            if url_match:
                extracted_url = url_match.group(1)
                print(f"提取到链接: {extracted_url}")
            else:
                extracted_url = user_input
                
            # 调用AI
            answer = call_coze_bot(f"帮我提取并分析这个链接的内容，并改写成小红书文案：{extracted_url}")
            
            if answer:
                print("\n" + "="*40)
                print("智能体回复：\n")
                print(answer)
                print("="*40)
                # 保存到本地
                save_result(answer)
                
        except KeyboardInterrupt:
            print("\n再见！")
            break
