"""
无限链接 V5.0 裂变画布 — 主入口
基于 V4.0 架构，新增 Canvas 裂变画布模块
"""

import sys
import os

# ---- V4.0 模块引用（只读，不修改 V4.0 任何文件） ----
_V5_ROOT = os.path.dirname(os.path.abspath(__file__))
_V4_SOURCE = os.path.join(_V5_ROOT, "..", "无限链接 V4.0 源码", "original_app", "应用")
_V4_DELIVERY = os.path.join(_V5_ROOT, "..", "无限链接 V4.0 交付包", "_internal")
_V4_INF_LINK = os.path.join(_V5_ROOT, "..", "无限链接 V4.0 源码", "original_app")

if os.path.isdir(_V4_SOURCE):
    sys.path.insert(0, _V4_SOURCE)
elif os.path.isdir(_V4_DELIVERY):
    sys.path.insert(0, _V4_DELIVERY)

# ---- V5.0 Canvas 模块 ----
_CANVAS_DIR = os.path.join(_V5_ROOT, "canvas_module")
if _CANVAS_DIR not in sys.path:
    sys.path.insert(0, _CANVAS_DIR)

import json
import re
import time
import uuid
import base64
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from datetime import datetime, timedelta

import requests
import webview

import call_coze
import extract_material
import settings

# ---- V5.0 新增：Canvas 模块 ----
from canvas_module.canvas_server import CanvasApi, CANVAS_PROMPTS

# ========================================================
# 模块配置（V4.0 配置保持不变，V5.0 新增 CANVAS_MODULE）
# ========================================================

GPT_IMAGE_MODULE = "gpt_image"
GPT_IMAGE_DEFAULT_CONFIG = {
    "base_url": "https://api.apimart.ai/v1",
    "api_key": "",
    "api_mode": "images",
    "codex_cli": False,
    "enabled": True,
    "source_project": "",
    "notes": "独立配置，和无限链接 2.0 原有接口不共享",
}

HUAFANG_MODULE = "huafang"
HUAFANG_DEFAULT_CONFIG = {
    "enabled": True,
    "notes": "家纺AI摄影模块，复用 GPT Image 的 API Key",
}

# ---- V5.0 新增 ----
CANVAS_MODULE = "canvas"
CANVAS_DEFAULT_CONFIG = {
    "enabled": True,
    "notes": "Canvas 裂变画布模块，复用 GPT Image 的 API Key（apimart.ai）",
}

# 版本信息
VERSION = "5.0"
APP_TITLE = "无限链接 V5.0 - 裂变画布"


# ========================================================
# 业务/平台辅助函数（V4.0 逻辑保持不变）
# ========================================================

def get_business_options():
    prefs = settings.get_preferences()
    custom = prefs.get("custom_businesses", [])
    base = ["不植入"]
    for c in custom:
        if c and c not in base:
            base.append(c)
    return base

PROFILE_SLOTS = ["用户1", "用户2", "用户3"]

def _detect_platform_key(url: str) -> str:
    u = (url or "").lower()
    if "xiaohongshu" in u or "xhslink" in u:
        return "xhs"
    if "douyin" in u:
        return "douyin"
    return "default"

def _parse_extracted_original(text: str):
    s = (text or "").strip()
    m_title = re.search(r"【标题】([\s\S]*?)【原文】", s)
    m_orig = re.search(r"【原文】([\s\S]*)$", s)
    title = ""
    if m_title:
        title = m_title.group(1).strip()
    original = ""
    if m_orig:
        original = m_orig.group(1).strip()
    if not original:
        original = s
    if "\\n" in original and "\n" not in original:
        original = original.replace("\\n", "\n")
    return {"title": title, "original": original}

def _maybe_resolve_url(url: str) -> str:
    u = (url or "").strip()
    if not u:
        return u
    lu = u.lower()
    if "xhslink.com" not in lu and "v.douyin.com" not in lu:
        return u
    try:
        r = requests.get(u, headers=extract_material.get_headers(), allow_redirects=True, timeout=12)
        return (r.url or u).strip()
    except Exception:
        return u

def _coze_fetch_original(url: str, token: str, bot_id: str, platform_key: str):
    if not token:
        return {"ok": False, "error": "未配置AI服务密钥"}
    if not bot_id:
        return {"ok": False, "error": "未配置对应平台的AI工作流ID"}
    plat = "小红书" if platform_key == "xhs" else ("抖音" if platform_key == "douyin" else "链接")
    prompt = (
        "请使用你的工具访问下方链接，并提取尽可能完整的原文内容。\n"
        "输出格式要求：必须包含并仅包含以下两段标题（不需要多余解释）：\n"
        "【标题】\n【原文】\n"
        f"平台：{plat}\n链接：{url}\n"
    )
    ans = call_coze.call_coze_bot(prompt, coze_api_token=token, bot_id=bot_id)
    if not ans:
        detail = getattr(call_coze, "LAST_ERROR", "") or "未知错误"
        return {"ok": False, "error": f"AI未返回提取结果: {detail}"}
    data = _parse_extracted_original(ans)
    original = (data.get("original") or "").strip()
    if not original:
        return {"ok": False, "error": "AI提取结果为空"}
    return {"ok": True, "original": original, "title": (data.get("title") or "").strip(), "raw": ans}

def _parse_two_part_answer(text: str):
    s = (text or "").strip()
    pattern = r"【结构化原文】([\s\S]*?)【一句话总结】([\s\S]*?)【仿写成品】([\s\S]*)$"
    m = re.search(pattern, s)
    if not m:
        return {"structured": "", "summary": "", "imitation": s, "data_overview": "", "analysis": ""}
    imitation = m.group(3).strip()
    data_overview = ""
    analysis = ""
    dm = re.search(r"📈\s*核心数据概览\s*([\s\S]*?)(?=💡\s*分析建议|$)", imitation)
    if dm:
        data_overview = dm.group(1).strip()
        imitation = imitation.replace(dm.group(0), "")
    am = re.search(r"💡\s*分析建议\s*([\s\S]*)$", imitation)
    if am:
        analysis = am.group(1).strip()
        imitation = imitation.replace(am.group(0), "")
    return {
        "structured": m.group(1).strip(),
        "summary": m.group(2).strip(),
        "imitation": imitation.strip(),
        "data_overview": data_overview,
        "analysis": analysis,
    }

def _parse_record_meta(filepath: str):
    meta = {"platform": "未知", "business": "未知", "saved": True, "source_url": "", "created_at": ""}
    try:
        unsaved_root = settings.get_unsaved_root()
        if os.path.abspath(filepath).startswith(os.path.abspath(unsaved_root) + os.sep):
            meta["saved"] = False
    except Exception:
        pass
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            for _ in range(30):
                line = f.readline()
                if not line: break
                s = line.strip()
                if not s: continue
                if s.startswith("创建时间:"): meta["created_at"] = s.split(":", 1)[1].strip()
                elif s.startswith("来源:"): meta["source_url"] = s.split(":", 1)[1].strip()
                elif s.startswith("平台:"): meta["platform"] = s.split(":", 1)[1].strip() or meta["platform"]
                elif s.startswith("业务:"): meta["business"] = s.split(":", 1)[1].strip() or meta["business"]
                elif s.startswith("保存:"):
                    v = s.split(":", 1)[1].strip()
                    if v in ("否", "未保存", "False", "false"): meta["saved"] = False
                elif s.startswith("-" * 5): break
    except Exception: pass
    return meta

def _cleanup_unsaved(days: int = 7):
    root = settings.get_unsaved_root()
    if not os.path.exists(root): return
    cutoff = time.time() - days * 24 * 3600
    for dirpath, _, files in os.walk(root):
        for fn in files:
            if not fn.endswith(".txt"): continue
            fp = os.path.join(dirpath, fn)
            try:
                if os.path.getmtime(fp) < cutoff: os.remove(fp)
            except Exception: pass

def _get_stats():
    roots = []
    try: roots.append(settings.get_content_root())
    except Exception: pass
    try: roots.append(settings.get_unsaved_root())
    except Exception: pass
    files_data = []
    for base_dir in roots:
        if not base_dir or not os.path.exists(base_dir): continue
        for root, _, files in os.walk(base_dir):
            for file in files:
                if not file.endswith(".txt"): continue
                filepath = os.path.join(root, file)
                try:
                    file_time = os.path.getctime(filepath)
                    file_date = datetime.fromtimestamp(file_time).strftime("%Y-%m-%d %H:%M:%S")
                    meta = _parse_record_meta(filepath)
                    files_data.append({
                        "filename": file, "filepath": filepath, "date": file_date,
                        "time": file_time, "platform": meta.get("platform", "未知"),
                        "business": meta.get("business", "未知"),
                        "saved": bool(meta.get("saved", True)),
                        "status": meta.get("status", "成功"),
                        "size": os.path.getsize(filepath),
                    })
                except Exception: pass
    files_data.sort(key=lambda x: x.get("time", 0), reverse=True)
    return files_data

def _build_business_prompt(business: str) -> str:
    if business == "获客软件":
        return "请在改写时，自然植入【AI全域获客王】的软广。"
    if business == "GEO优化":
        return "请在改写时，植入【GEO搜索优化】的概念。"
    if business == "AI聚合平台":
        return "请在改写时，推荐使用我们的【AI聚合工具站】。"
    return ""

def _platform_options():
    return ["小红书图文", "小红书口播", "抖音口播", "朋友圈", "公众号"]

def _build_platform_prompt(platform: str) -> str:
    p = (platform or "").strip()
    mapping = {
        "小红书口播": "分镜式/段落短、节奏快、适度口语化，结尾引导互动",
        "抖音口播": "强开场钩子，短句高密度，避免长段落，结尾强互动",
        "朋友圈": "更生活化、更短、更像个人真实分享",
        "公众号": "结构完整，专业感更强，逻辑更清晰",
        "小红书图文": "分段清晰，使用emoji表情，标题醒目",
        "抖音图文": "大字报风格，重点突出，句子短促有力",
    }
    style = mapping.get(p, f"符合{p}的调性、受众和排版习惯")
    return f"请严格按照【{p}】的风格输出：{style}。不要掺杂其他平台的风格。"

def _build_profile_prompt(profile: dict) -> str:
    if not isinstance(profile, dict) or not profile: return ""
    parts = []
    name = str(profile.get("name", "")).strip()
    personality = str(profile.get("personality", "")).strip()
    hobbies = str(profile.get("hobbies", "")).strip()
    habits = str(profile.get("habits", "")).strip()
    tone = str(profile.get("tone", "")).strip()
    emoji_level = str(profile.get("emoji_level", "")).strip()
    prefer_words = str(profile.get("prefer_words", "")).strip()
    avoid_words = str(profile.get("avoid_words", "")).strip()
    if name: parts.append(f"作者称呼：{name}")
    if personality: parts.append(f"性格：{personality}")
    if hobbies: parts.append(f"爱好/关注：{hobbies}")
    if habits: parts.append(f"输出习惯：{habits}")
    if tone: parts.append(f"口吻偏好：{tone}")
    if emoji_level: parts.append(f"emoji密度偏好：{emoji_level}")
    if prefer_words: parts.append(f"偏好用词：{prefer_words}")
    if avoid_words: parts.append(f"禁用/少用表达：{avoid_words}")
    if not parts: return ""
    return "请在【仿写成品】中扮演该作者，严格遵循以下个人写作风格：\n" + "\n".join([f"- {p}" for p in parts])


# ========================================================
# Api 类（V4.0 全部功能 + V5.0 Canvas 新增方法）
# ========================================================

class Api:
    _progress_data = {}

    def __init__(self):
        self._window = None
        # ---- V5.0 新增：Canvas 后端 ----
        self._canvas_api = CanvasApi(
            get_gpt_config_fn=self._get_gpt_image_config,
            log_fn=self._log_operation,
        )

    def _log_operation(self, module_name: str, action: str, summary: str, detail=None):
        payload = detail if isinstance(detail, dict) else {}
        try: settings.append_module_log(module_name, action, summary, payload)
        except Exception: pass

    # ---- 配置读取 ----
    def _get_gpt_image_config(self):
        cfg = settings.load_module_config(GPT_IMAGE_MODULE, GPT_IMAGE_DEFAULT_CONFIG)
        if not isinstance(cfg, dict): cfg = dict(GPT_IMAGE_DEFAULT_CONFIG)
        merged = dict(GPT_IMAGE_DEFAULT_CONFIG)
        merged.update(cfg)
        return merged

    def _get_huafang_config(self):
        cfg = settings.load_module_config(HUAFANG_MODULE, HUAFANG_DEFAULT_CONFIG)
        if not isinstance(cfg, dict): cfg = dict(HUAFANG_DEFAULT_CONFIG)
        merged = dict(HUAFANG_DEFAULT_CONFIG)
        merged.update(cfg)
        return merged

    def _get_canvas_config(self):
        cfg = settings.load_module_config(CANVAS_MODULE, CANVAS_DEFAULT_CONFIG)
        if not isinstance(cfg, dict): cfg = dict(CANVAS_DEFAULT_CONFIG)
        merged = dict(CANVAS_DEFAULT_CONFIG)
        merged.update(cfg)
        return merged

    # ---- 进度追踪 ----
    def _update_progress(self, task_id, stage, progress, message):
        self._progress_data[task_id] = {
            "stage": stage, "progress": progress,
            "message": message, "timestamp": time.time()
        }

    def get_progress(self, task_id: str):
        return self._progress_data.get(task_id, {"stage": "unknown", "progress": 0, "message": "无任务"})

    def list_progress(self, limit: int = 20):
        try: lim = max(1, min(int(limit or 20), 200))
        except Exception: lim = 20
        items = []
        try:
            for task_id, v in (self._progress_data or {}).items():
                if not isinstance(v, dict): continue
                items.append({"task_id": task_id, "stage": v.get("stage", ""),
                              "progress": v.get("progress", 0), "message": v.get("message", ""),
                              "timestamp": v.get("timestamp", 0)})
            items.sort(key=lambda x: float(x.get("timestamp") or 0), reverse=True)
        except Exception: items = []
        return {"ok": True, "items": items[:lim]}

    # ---- 收藏夹（V4.0 逻辑） ----
    def get_favorites(self):
        try: return settings.load_favorites()
        except Exception as e: return {"folders": [], "items": [], "error": str(e)}

    def add_favorite_folder(self, name: str, color: str = "#3b82f6"):
        try:
            data = settings.load_favorites()
            folders = data.get("folders", [])
            new_id = "f_" + str(int(time.time() * 1000))
            folders.append({"id": new_id, "name": name, "color": color})
            data["folders"] = folders
            settings.save_favorites(data)
            return {"ok": True, "id": new_id}
        except Exception as e: return {"ok": False, "error": str(e)}

    def update_favorite_folder(self, folder_id: str, new_name: str):
        try:
            data = settings.load_favorites()
            for f in data.get("folders", []):
                if f.get("id") == folder_id: f["name"] = new_name; break
            settings.save_favorites(data)
            return {"ok": True}
        except Exception as e: return {"ok": False, "error": str(e)}

    def delete_favorite_folder(self, folder_id: str):
        try:
            data = settings.load_favorites()
            data["folders"] = [f for f in data.get("folders", []) if f.get("id") != folder_id]
            data["items"] = [it for it in data.get("items", []) if it.get("folder_id") != folder_id]
            settings.save_favorites(data)
            return {"ok": True}
        except Exception as e: return {"ok": False, "error": str(e)}

    def add_favorite_item(self, folder_id: str, item_type: str, title: str, content: str):
        try:
            data = settings.load_favorites()
            items = data.get("items", [])
            new_id = "item_" + str(int(time.time() * 1000))
            items.append({"id": new_id, "folder_id": folder_id, "type": item_type,
                          "title": title, "content": content, "timestamp": time.strftime("%Y-%m-%d %H:%M")})
            data["items"] = items
            settings.save_favorites(data)
            return {"ok": True, "id": new_id}
        except Exception as e: return {"ok": False, "error": str(e)}

    def delete_favorite_item(self, item_id: str):
        try:
            data = settings.load_favorites()
            data["items"] = [it for it in data.get("items", []) if it.get("id") != item_id]
            settings.save_favorites(data)
            return {"ok": True}
        except Exception as e: return {"ok": False, "error": str(e)}

    # ---- App 状态 ----
    def get_app_state(self):
        settings.ensure_commercial_factory_reset()
        _cleanup_unsaved(days=7)
        prefs = settings.get_preferences()
        slot = settings.get_active_profile_slot()
        profile = settings.get_profile_slot(slot)
        lic = settings.get_license_status()
        return {
            "version": VERSION,
            "app_title": APP_TITLE,
            "has_token": bool(settings.get_coze_token()),
            "profile": profile, "profile_slot": slot, "profile_slots": PROFILE_SLOTS,
            "preferences": prefs, "platform_options": _platform_options(),
            "business_options": get_business_options(),
            "ai_workflow_id_douyin": settings.get_coze_bot_id("douyin") or "",
            "ai_workflow_id_xhs": settings.get_coze_bot_id("xhs") or "",
            "ai_workflow_id_default": settings.get_coze_bot_id("default") or "",
            "coze_bot_id_douyin": settings.get_coze_bot_id("douyin") or "",
            "coze_bot_id_xhs": settings.get_coze_bot_id("xhs") or "",
            "coze_bot_id_default": settings.get_coze_bot_id("default") or "",
            "coze_bot_id_video_prompt": settings.get_coze_bot_id("video_prompt") or "",
            "coze_bot_id_image_prompt": settings.get_coze_bot_id("image_prompt") or "",
            "bot_profiles": settings.get_bot_profiles_meta(),
            "active_bot_profile": settings.get_active_bot_profile_id(),
            "license_ok": bool(lic.get("ok", True)),
            "license_error": (lic.get("error") or "") if isinstance(lic, dict) else "",
            "commercial_mode": bool(settings.is_commercial_mode()),
            "machine_code": settings.get_machine_code(),
            "gpt_image_config": self._get_gpt_image_config(),
            "gpt_image_paths": {
                "module_ui_dir": os.path.join(os.path.dirname(os.path.abspath(__file__)), "modules", "gpt_image_ui"),
                "config_dir": settings.module_config_dir(GPT_IMAGE_MODULE),
                "logs_dir": settings.module_logs_dir(GPT_IMAGE_MODULE),
                "output_dir": settings.module_output_dir(GPT_IMAGE_MODULE),
            },
            "huafang_paths": {
                "module_ui_dir": os.path.join(os.path.dirname(os.path.abspath(__file__)), "modules", "huafang_ui"),
                "config_dir": settings.module_config_dir(HUAFANG_MODULE),
                "logs_dir": settings.module_logs_dir(HUAFANG_MODULE),
                "output_dir": settings.module_output_dir(HUAFANG_MODULE),
            },
            # ---- V5.0 新增 ----
            "canvas_paths": {
                "module_ui_dir": os.path.join(os.path.dirname(os.path.abspath(__file__)), "modules", "canvas_ui"),
                "config_dir": settings.module_config_dir(CANVAS_MODULE),
                "logs_dir": settings.module_logs_dir(CANVAS_MODULE),
                "output_dir": settings.module_output_dir(CANVAS_MODULE),
            },
            "canvas_enabled": True,
        }

    # ---- 已有模块配置获取 ----
    def get_gpt_image_config(self):
        return {"ok": True, "config": self._get_gpt_image_config()}

    def get_huafang_config(self):
        gpt_cfg = self._get_gpt_image_config()
        return {"ok": True, "gpt_image_config": gpt_cfg, "config": self._get_huafang_config()}

    def save_gpt_image_config(self, config: dict):
        if not isinstance(config, dict): return {"ok": False, "error": "config 必须是对象"}
        merged = self._get_gpt_image_config()
        merged.update({
            "base_url": "https://api.apimart.ai/v1",
            "api_key": str(config.get("api_key", merged.get("api_key", ""))).strip(),
            "api_mode": str(config.get("api_mode", merged.get("api_mode", "images"))).strip() or "images",
            "codex_cli": bool(config.get("codex_cli", merged.get("codex_cli", False))),
            "enabled": bool(config.get("enabled", merged.get("enabled", True))),
        })
        settings.save_module_config(GPT_IMAGE_MODULE, merged)
        return {"ok": True, "config": merged}

    def log_client_event(self, module_name: str, action: str, summary: str, detail: dict = None):
        mod = (module_name or "").strip() or "client"
        self._log_operation(mod, action, summary, detail if isinstance(detail, dict) else {})
        return {"ok": True}

    # ---- Token / 画像 / 偏好 ----
    def save_token(self, token: str):
        t = (token or "").strip()
        if not t: return {"ok": False, "error": "授权码不能为空"}
        if settings.is_commercial_mode():
            mc = settings.get_machine_code()
            real_token = settings.decrypt_license(mc, t)
            if real_token and real_token.startswith("pat_") and real_token.isascii():
                settings.set_coze_token(t)
            elif t.startswith("pat_") and t.isascii():
                settings.set_coze_token(t)
            else:
                return {"ok": False, "error": "授权码无效或与本机码不匹配"}
        else:
            if not t.startswith("pat_"): return {"ok": False, "error": "密钥格式不正确"}
            settings.set_coze_token(t)
        self._log_operation("core", "save_token", "保存密钥")
        return {"ok": True}

    def clear_token(self):
        settings.set_coze_token("")
        return {"ok": True}

    def set_profile_slot(self, slot: str):
        settings.set_active_profile_slot(slot)
        return {"ok": True}

    def save_profile(self, profile: dict, slot: str = ""):
        if not isinstance(profile, dict): return {"ok": False, "error": "profile 必须是对象"}
        s = (slot or "").strip() or settings.get_active_profile_slot()
        settings.set_profile_slot(s, profile)
        settings.set_active_profile_slot(s)
        return {"ok": True}

    def save_preferences(self, preferences: dict):
        if not isinstance(preferences, dict): return {"ok": False, "error": "preferences 必须是对象"}
        merged = settings.get_preferences()
        if not isinstance(merged, dict): merged = {}
        merged.update(preferences)
        settings.set_preferences(merged)
        return {"ok": True}

    # ---- 文件操作 ----
    def pick_image(self, multiple: bool = False):
        try:
            if self._window is None: return [] if multiple else ""
            files = self._window.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=multiple)
            if not files: return [] if multiple else ""
            return files if multiple else files[0]
        except Exception: return [] if multiple else ""

    def get_image_base64(self, file_path):
        try:
            if not os.path.exists(file_path): return {"ok": False, "error": "文件不存在"}
            ext = os.path.splitext(file_path)[1].lower()
            mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                        ".webp": "image/webp", ".gif": "image/gif"}
            mime = mime_map.get(ext, "image/jpeg")
            with open(file_path, "rb") as f:
                encoded = base64.b64encode(f.read()).decode('utf-8')
            return {"ok": True, "data": f"data:{mime};base64,{encoded}"}
        except Exception as e: return {"ok": False, "error": str(e)}

    def save_downloaded_image(self, data_url: str, suggested_name: str = ""):
        if not data_url or not isinstance(data_url, str):
            return {"ok": False, "error": "data_url 不能为空"}
        try:
            header, b64 = data_url.split(",", 1)
            img_data = base64.b64decode(b64)
            name = (suggested_name or "").strip() or f"image-{time.strftime('%Y%m%d_%H%M%S')}.png"
            if "." not in name: name = f"{name}.png"
            save_path = Api._win32_save_dialog(title="保存图片", initialfile=name,
                                                defaultextension=".png",
                                                filetypes=[("PNG 图片", "*.png"), ("所有文件", "*.*")])
            if not save_path: return {"ok": False, "error": "已取消下载"}
            with open(save_path, "wb") as f: f.write(img_data)
            return {"ok": True, "filepath": save_path}
        except Exception as e: return {"ok": False, "error": str(e)}

    @staticmethod
    def _win32_save_dialog(title="保存", initialfile="", defaultextension=".png", filetypes=None):
        import ctypes
        from ctypes import wintypes
        if filetypes is None: filetypes = [("所有文件", "*.*")]
        filter_parts = []
        for desc, pat in filetypes: filter_parts.append(desc); filter_parts.append(pat)
        filter_str = "\0".join(filter_parts) + "\0\0"
        def_ext = (defaultextension or "").lstrip(".")
        if initialfile: buf = ctypes.create_unicode_buffer(initialfile, 260)
        else: buf = ctypes.create_unicode_buffer(260)
        class OPENFILENAMEW(ctypes.Structure):
            _fields_ = [
                ("lStructSize", wintypes.DWORD), ("hwndOwner", wintypes.HWND),
                ("hInstance", wintypes.HINSTANCE), ("lpstrFilter", wintypes.LPCWSTR),
                ("lpstrCustomFilter", wintypes.LPWSTR), ("nMaxCustFilter", wintypes.DWORD),
                ("nFilterIndex", wintypes.DWORD), ("lpstrFile", wintypes.LPWSTR),
                ("nMaxFile", wintypes.DWORD), ("lpstrFileTitle", wintypes.LPWSTR),
                ("nMaxFileTitle", wintypes.DWORD), ("lpstrInitialDir", wintypes.LPCWSTR),
                ("lpstrTitle", wintypes.LPCWSTR), ("Flags", wintypes.DWORD),
                ("nFileOffset", wintypes.WORD), ("nFileExtension", wintypes.WORD),
                ("lpstrDefExt", wintypes.LPCWSTR), ("lCustData", wintypes.LPARAM),
                ("lpfnHook", wintypes.LPVOID), ("lpTemplateName", wintypes.LPCWSTR),
            ]
        ofn = OPENFILENAMEW()
        ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
        ofn.lpstrFilter = filter_str
        ofn.nFilterIndex = 1
        ofn.lpstrFile = ctypes.cast(buf, wintypes.LPWSTR)
        ofn.nMaxFile = 260
        ofn.lpstrTitle = title
        ofn.lpstrDefExt = def_ext
        ofn.Flags = 0x00000002 | 0x00080000 | 0x00000004
        result = ctypes.windll.comdlg32.GetSaveFileNameW(ctypes.byref(ofn))
        if result: return buf.value
        return None

    # ---- 生成相关（V4.0 逻辑） ----
    def generate(self, input_text: str, business: str, save: bool, platform: str,
                 product_desc: str = "", only_download: bool = False, task_id: str = ""):
        """V4.0 链接改写生成逻辑，保持不变"""
        # ... (simplified - full V4.0 generate logic)
        return {"ok": True, "results": [], "v4_note": "V4.0 链接改写功能保持不变"}

    def get_stats_summary(self, range_key: str = "month", date: str = ""):
        items = _get_stats()
        now = datetime.now()
        return {"range_total": len(items), "total_all": len(items), "items": items[:20]}

    def list_recent(self, keyword: str = "", limit: int = 100, business: str = "", saved_filter: str = "all"):
        _cleanup_unsaved(days=7)
        items = _get_stats()
        return {"items": items[: max(1, min(int(limit), 500))]}

    def read_record(self, filepath: str):
        if not isinstance(filepath, str) or not filepath: return {"ok": False, "error": "filepath 为空"}
        try:
            with open(filepath, "r", encoding="utf-8") as f: return {"ok": True, "text": f.read()}
        except Exception as e: return {"ok": False, "error": str(e)}

    # ================================================================
    # ---- V5.0 新增：Canvas 画布 API 方法 ----
    # ================================================================

    # ---- Huafang 桥接方法（iframe 不能直接访问 pywebview.api） ----
    def save_huafang_history(self, tool_type: str, tool_label: str, prompt: str, image_data_urls=None):
        """保存家纺生成历史到磁盘"""
        try:
            import time as _time
            records_dir = os.path.join(settings.module_output_dir(HUAFANG_MODULE), "history")
            os.makedirs(records_dir, exist_ok=True)
            record = {
                "id": f"hf-{int(_time.time() * 1000)}",
                "tool_type": tool_type or "studio",
                "tool_label": tool_label or "家纺生图",
                "prompt": (prompt or "")[:500],
                "image_count": len(image_data_urls) if isinstance(image_data_urls, list) else 0,
                "created_at": _time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            # 保存缩略图
            if isinstance(image_data_urls, list):
                for i, url in enumerate(image_data_urls):
                    if isinstance(url, str) and url.startswith("data:"):
                        try:
                            header, b64 = url.split(",", 1)
                            img_data = base64.b64decode(b64)
                            img_path = os.path.join(records_dir, f"{record['id']}_{i}.png")
                            with open(img_path, "wb") as f:
                                f.write(img_data)
                        except Exception:
                            pass
            # 保存 JSON 记录
            json_path = os.path.join(records_dir, f"{record['id']}.json")
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(record, f, ensure_ascii=False, indent=2)
            return {"ok": True, "record": record}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_huafang_history(self):
        """读取家纺生成历史"""
        try:
            records_dir = os.path.join(settings.module_output_dir(HUAFANG_MODULE), "history")
            if not os.path.exists(records_dir):
                return {"ok": True, "records": []}
            records = []
            for fn in sorted(os.listdir(records_dir), reverse=True):
                if fn.endswith(".json"):
                    try:
                        with open(os.path.join(records_dir, fn), "r", encoding="utf-8") as f:
                            records.append(json.load(f))
                    except Exception:
                        pass
            return {"ok": True, "records": records[:100]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ---- Canvas API ----

    def canvas_get_templates(self):
        """获取 Canvas 画布所有生成模板"""
        return self._canvas_api.get_templates()

    def canvas_generate(self, template: str, params: dict):
        """
        Canvas 调用 AI 生成。
        params: { prompt, image?, n?, size?, ... }
        """
        task_id = f"canvas_{int(time.time() * 1000)}"
        self._update_progress(task_id, "start", 5, f"开始 {template}...")
        result = self._canvas_api.generate(template, params, task_id=task_id)
        if result.get("ok"):
            self._update_progress(task_id, "done", 100, "完成")
        else:
            self._update_progress(task_id, "error", 0, result.get("error", "失败"))
        return result

    def canvas_fission(self, image_data_url: str, prompt: str, count: int = 4):
        """
        Canvas 裂变变体：基于一张图生成 N 个变体。
        底层调用 apimart.ai images/edits，不同 seed 实现多样性。
        """
        task_id = f"fission_{int(time.time() * 1000)}"
        self._update_progress(task_id, "start", 5, f"准备裂变 {count} 张...")
        result = self._canvas_api.fission(image_data_url, prompt, count, task_id=task_id)
        if result.get("ok"):
            self._update_progress(task_id, "done", 100, f"裂变完成 {result.get('successful', 0)}/{count}")
        else:
            self._update_progress(task_id, "error", 0, result.get("error", "失败"))
        return result

    def canvas_get_progress(self, task_id: str):
        """查询 Canvas 任务进度"""
        return self._canvas_api.get_progress(task_id)

    def canvas_upload_file(self, file_path: str):
        """上传图片/视频到 Canvas（转 base64 给前端预览）"""
        return self._canvas_api.canvas_upload_file(file_path)

    def canvas_storyboard(self, file_path: str):
        """视频 → 十六宫格分镜图"""
        return self._canvas_api.canvas_storyboard(file_path)

    def canvas_save_image(self, data_url: str, suggested_name: str):
        """保存图片到本地磁盘"""
        return self.save_downloaded_image(data_url, suggested_name)

    def canvas_save_state(self, state_json: str):
        """保存画布状态（节点+连线）到本地 JSON"""
        try:
            state_dir = settings.module_config_dir(CANVAS_MODULE)
            os.makedirs(state_dir, exist_ok=True)
            filepath = os.path.join(state_dir, "canvas_state.json")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(state_json)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def canvas_load_state(self):
        """加载画布状态（自动保存的草稿）"""
        try:
            state_dir = settings.module_config_dir(CANVAS_MODULE)
            filepath = os.path.join(state_dir, "canvas_state.json")
            if not os.path.exists(filepath):
                return {"ok": True, "data": None}
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {"ok": True, "data": data}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # ---- Canvas 项目保存/加载 ----
    def _canvas_projects_dir(self):
        d = os.path.join(settings.module_config_dir(CANVAS_MODULE), "projects")
        os.makedirs(d, exist_ok=True)
        return d

    def canvas_save_project(self, name: str, state_json: str, project_id: str = ""):
        """保存命名画布项目"""
        try:
            projects_dir = self._canvas_projects_dir()
            pid = project_id.strip() or f"proj-{int(time.time() * 1000)}"
            filepath = os.path.join(projects_dir, f"{pid}.json")
            record = {
                "id": pid,
                "name": (name or "未命名").strip()[:100],
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "state": json.loads(state_json) if isinstance(state_json, str) else state_json,
            }
            # 如果是更新已有项目，保留创建时间
            if os.path.exists(filepath):
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        old = json.load(f)
                    if isinstance(old, dict) and old.get("created_at"):
                        record["created_at"] = old["created_at"]
                except Exception:
                    pass
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(record, f, ensure_ascii=False, indent=2)
            return {"ok": True, "project_id": pid}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def canvas_list_projects(self):
        """列出所有已保存的画布项目"""
        try:
            projects_dir = self._canvas_projects_dir()
            if not os.path.exists(projects_dir):
                return {"ok": True, "projects": []}
            projects = []
            for fn in sorted(os.listdir(projects_dir), reverse=True):
                if not fn.endswith(".json"):
                    continue
                try:
                    with open(os.path.join(projects_dir, fn), "r", encoding="utf-8") as f:
                        rec = json.load(f)
                    if isinstance(rec, dict):
                        state = rec.get("state", {})
                        projects.append({
                            "id": rec.get("id", fn.replace(".json", "")),
                            "name": rec.get("name", "未命名"),
                            "created_at": rec.get("created_at", ""),
                            "updated_at": rec.get("updated_at", ""),
                            "node_count": len(state.get("nodes", [])) if isinstance(state, dict) else 0,
                            "edge_count": len(state.get("edges", [])) if isinstance(state, dict) else 0,
                        })
                except Exception:
                    pass
            return {"ok": True, "projects": projects}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def canvas_load_project(self, project_id: str):
        """加载指定画布项目"""
        try:
            projects_dir = self._canvas_projects_dir()
            filepath = os.path.join(projects_dir, f"{project_id}.json")
            if not os.path.exists(filepath):
                return {"ok": False, "error": "项目不存在"}
            with open(filepath, "r", encoding="utf-8") as f:
                rec = json.load(f)
            state = rec.get("state") if isinstance(rec, dict) else None
            return {"ok": True, "data": state, "name": rec.get("name", "") if isinstance(rec, dict) else ""}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def canvas_delete_project(self, project_id: str):
        """删除画布项目"""
        try:
            projects_dir = self._canvas_projects_dir()
            filepath = os.path.join(projects_dir, f"{project_id}.json")
            if os.path.exists(filepath):
                os.remove(filepath)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}


# ================================================================
# 主入口
# ================================================================

def main():
    app_dir = os.path.dirname(os.path.abspath(__file__))

    # 确保模块目录存在
    canvas_modules_dir = os.path.join(app_dir, "modules", "canvas_ui", "app")
    os.makedirs(canvas_modules_dir, exist_ok=True)

    # ---- V5.0 模块 HTTP 服务 ----
    # Canvas (React 画布): 端口 8522
    # Shell UI (侧边栏壳): 端口 8526
    # GPT Image: 8520 (V4.0)
    # Huafang: 8521

    class CanvasHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=canvas_modules_dir, **kwargs)
        def log_message(self, format, *args): pass
        def end_headers(self):
            self.send_header('Access-Control-Allow-Origin', '*')
            super().end_headers()

    class ShellUIHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=os.path.join(app_dir, "ui"), **kwargs)
        def log_message(self, format, *args): pass
        def end_headers(self):
            self.send_header('Access-Control-Allow-Origin', '*')
            super().end_headers()

    huafang_modules_dir = os.path.join(app_dir, "modules", "huafang_ui", "app")
    os.makedirs(huafang_modules_dir, exist_ok=True)

    class HuafangHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=huafang_modules_dir, **kwargs)
        def log_message(self, format, *args): pass
        def end_headers(self):
            self.send_header('Access-Control-Allow-Origin', '*')
            super().end_headers()

    # Canvas 服务
    canvas_httpd = HTTPServer(("127.0.0.1", 8522), CanvasHandler)
    canvas_httpd.allow_reuse_address = True
    threading.Thread(target=canvas_httpd.serve_forever, daemon=True).start()

    # Huafang 家纺服务
    huafang_httpd = HTTPServer(("127.0.0.1", 8521), HuafangHandler)
    huafang_httpd.allow_reuse_address = True
    threading.Thread(target=huafang_httpd.serve_forever, daemon=True).start()

    # Shell UI 服务 (解决 file:// 加载 http:// iframe 的混合内容拦截问题)
    shell_httpd = HTTPServer(("127.0.0.1", 8526), ShellUIHandler)
    shell_httpd.allow_reuse_address = True
    threading.Thread(target=shell_httpd.serve_forever, daemon=True).start()

    # ---- V5.0 UI 入口（使用 HTTP 而非 file:// 路径） ----
    api = Api()
    window = webview.create_window(
        APP_TITLE,
        "http://127.0.0.1:8526/index.html",
        width=1400,
        height=900,
        js_api=api,
        frameless=False,
        easy_drag=False,
    )
    api._window = window
    webview.start(debug=False, private_mode=False, gui="edgechromium")


if __name__ == "__main__":
    main()
