import json
import os
import sys
import hashlib
import uuid
import platform
from typing import Any, Dict, Optional


DEFAULT_BOTID_MAP = {
    "douyin": "7618495024817045542",
    "xhs": "7619240654866579502",
    "video_prompt": "7622920968784511012",
    "image_prompt": "7623284887231627279",
}

_ADMIN_SALT = "ZIMEITI_ADMIN_V1"


def app_base_dir() -> str:
    try:
        if getattr(sys, "frozen", False):
            return os.path.dirname(sys.executable)
    except Exception:
        pass
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def is_commercial_mode() -> bool:
    """是否商用交付模式，当前为了确保交付包干净，强制开启出厂重置逻辑，并在特定目录下工作"""
    # 强制让所有发出去的版本都被视为“商用模式”，从而触发重置并生成独立目录
    return getattr(sys, "frozen", False) or os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "botid_readonly.json"))


def get_machine_code() -> str:
    parts = [
        platform.node() or "",
        platform.system() or "",
        platform.machine() or "",
        platform.release() or "",
        hex(uuid.getnode()),
    ]
    raw = "|".join(parts).encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()[:16].upper()


def _migrate_config_inplace(cfg: Dict[str, Any]) -> bool:
    changed = False
    if not isinstance(cfg, dict):
        return False

    if not cfg.get("ai_api_token") and isinstance(cfg.get("coze_api_token"), str) and cfg.get("coze_api_token").strip():
        cfg["ai_api_token"] = cfg.get("coze_api_token").strip()
        changed = True

    prefs = cfg.get("preferences")
    if isinstance(prefs, dict):
        if not prefs.get("ai_workflow_id_douyin") and isinstance(prefs.get("coze_bot_id_douyin"), str) and prefs.get("coze_bot_id_douyin").strip():
            prefs["ai_workflow_id_douyin"] = prefs.get("coze_bot_id_douyin").strip()
            changed = True
        if not prefs.get("ai_workflow_id_xhs") and isinstance(prefs.get("coze_bot_id_xhs"), str) and prefs.get("coze_bot_id_xhs").strip():
            prefs["ai_workflow_id_xhs"] = prefs.get("coze_bot_id_xhs").strip()
            changed = True
        if not prefs.get("ai_workflow_id_default") and isinstance(prefs.get("coze_bot_id_default"), str) and prefs.get("coze_bot_id_default").strip():
            prefs["ai_workflow_id_default"] = prefs.get("coze_bot_id_default").strip()
            changed = True
        cfg["preferences"] = prefs

    return changed


def _config_dir() -> str:
    """返回配置文件所在目录。对于商用交付版，直接在其所在的本地目录下生成一个独立的 config 文件夹，避免污染系统 APPDATA"""
    if getattr(sys, "frozen", False):
        # 如果是打包好的exe，将配置和缓存放在exe同级的 config 文件夹中
        base = os.path.join(os.path.dirname(sys.executable), "config")
    else:
        # 开发模式还是用系统缓存
        appdata = os.environ.get("APPDATA")
        if appdata:
            base = os.path.join(appdata, "zimeiti")
        else:
            base = os.path.join(os.path.expanduser("~"), ".zimeiti")
    os.makedirs(base, exist_ok=True)
    return base

def favorites_path() -> str:
    return os.path.join(_config_dir(), "favorites.json")

def config_path() -> str:
    return os.path.join(_config_dir(), "config.json")


def load_config() -> Dict[str, Any]:
    path = config_path()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            if _migrate_config_inplace(data):
                try:
                    save_config(data)
                except Exception:
                    pass
            return data
        return {}
    except Exception:
        return {}


def save_config(cfg: Dict[str, Any]) -> None:
    path = config_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=4)

def load_favorites() -> Dict[str, Any]:
    path = favorites_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"folders": [], "items": []}

def save_favorites(data: Dict[str, Any]) -> None:
    path = favorites_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def audit_log_path() -> str:
    return os.path.join(_config_dir(), "audit_log.txt")


def append_audit_log(event: str, detail: Dict[str, Any]) -> None:
    try:
        import datetime

        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = {"ts": ts, "event": (event or "").strip(), "detail": detail if isinstance(detail, dict) else {}}
        with open(audit_log_path(), "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except Exception:
        return


def module_dir(module_name: str, section: str) -> str:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    safe_module = (module_name or "").strip() or "default"
    path = os.path.join(base_dir, section, safe_module)
    os.makedirs(path, exist_ok=True)
    return path


def module_config_dir(module_name: str) -> str:
    return module_dir(module_name, "config")


def module_logs_dir(module_name: str) -> str:
    return module_dir(module_name, "logs")


def module_output_dir(module_name: str) -> str:
    return module_dir(module_name, "output")


def module_config_path(module_name: str) -> str:
    return os.path.join(module_config_dir(module_name), "config.json")


def module_log_path(module_name: str) -> str:
    return os.path.join(module_logs_dir(module_name), "operation_log.jsonl")


def load_module_config(module_name: str, default: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    path = module_config_path(module_name)
    if not os.path.exists(path):
        return dict(default or {})
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            merged = dict(default or {})
            merged.update(data)
            return merged
    except Exception:
        pass
    return dict(default or {})


def save_module_config(module_name: str, cfg: Dict[str, Any]) -> None:
    path = module_config_path(module_name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg if isinstance(cfg, dict) else {}, f, ensure_ascii=False, indent=4)


def append_module_log(module_name: str, action: str, summary: str, detail: Optional[Dict[str, Any]] = None) -> None:
    try:
        import datetime

        line = {
            "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "module": (module_name or "").strip() or "default",
            "action": (action or "").strip(),
            "summary": (summary or "").strip(),
            "detail": detail if isinstance(detail, dict) else {},
        }
        with open(module_log_path(module_name), "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")
    except Exception:
        return


def _readonly_botid_map_candidates() -> list:
    base = app_base_dir()
    return [
        os.path.join(base, "botid_readonly.json"),
        os.path.join(base, "_internal", "botid_readonly.json"),
    ]


def load_readonly_botid_map() -> Dict[str, str]:
    for path in _readonly_botid_map_candidates():
        try:
            if not os.path.exists(path):
                continue
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                out: Dict[str, str] = {}
                for k, v in data.items():
                    ks = str(k).strip().lower()
                    vs = str(v).strip()
                    if ks and vs:
                        out[ks] = vs
                if out:
                    return out
        except Exception:
            pass
    # Fallback to hardcoded defaults if file not found
    return {
        "douyin": "7618495024817045542",
        "xhs": "7619240654866579502",
        "video_prompt": "7622920968784511012",
        "image_prompt": "7623284887231627279"
    }


def get_admin_code() -> str:
    mc = get_machine_code()
    raw = (mc + "|" + _ADMIN_SALT).encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()[:8].upper()


def verify_admin_code(code: str) -> bool:
    c = (code or "").strip()
    if not c:
        return False
    mc = get_machine_code()
    if c == mc:
        return True
    return c.upper() == get_admin_code()


import base64

def encrypt_license(machine_code: str, token: str) -> str:
    key_bytes = machine_code.encode('utf-8')
    text_bytes = token.encode('utf-8')
    encrypted = bytearray()
    for i in range(len(text_bytes)):
        encrypted.append(text_bytes[i] ^ key_bytes[i % len(key_bytes)])
    return base64.b64encode(encrypted).decode('utf-8')

def decrypt_license(machine_code: str, license_code: str) -> Optional[str]:
    try:
        key_bytes = machine_code.encode('utf-8')
        enc_bytes = base64.b64decode(license_code.strip())
        decrypted = bytearray()
        for i in range(len(enc_bytes)):
            decrypted.append(enc_bytes[i] ^ key_bytes[i % len(key_bytes)])
        return decrypted.decode('utf-8')
    except Exception:
        return None

def get_ai_token() -> Optional[str]:
    cfg = load_config()
    token = cfg.get("ai_api_token") or cfg.get("coze_api_token")
    
    if is_commercial_mode():
        if not isinstance(token, str) or not token.strip():
            return None
        t = token.strip()
        # 先尝试解密（授权码模式）
        mc = get_machine_code()
        real_token = decrypt_license(mc, t)
        if real_token and real_token.startswith("pat_") and real_token.isascii():
            return real_token
        # 解密失败时，检查是否为直接输入的 API Key
        if t.startswith("pat_") and t.isascii():
            return t
        return None
    
    # 开发模式下允许读取环境变量
    env_token = os.environ.get("AI_TOKEN") or os.environ.get("API_TOKEN") or os.environ.get("COZE_API_TOKEN")
    if env_token:
        t = env_token.strip()
        if t.startswith("pat_") and t.isascii():
            return t
            
    if isinstance(token, str) and token.strip():
        t = token.strip()
        # 先尝试解密（支持加密授权码在非商业模式下也能使用）
        mc = get_machine_code()
        real_token = decrypt_license(mc, t)
        if real_token and real_token.startswith("pat_") and real_token.isascii():
            return real_token
        # 解密失败时检查是否为直接输入的 API Key
        if t.startswith("pat_") and t.isascii():
            return t
    return None

def get_license_status() -> Dict[str, Any]:
    if not is_commercial_mode():
        return {"ok": True, "error": ""}
    # 商业模式下，尝试解密 token 即可验证授权状态
    cfg = load_config()
    token = cfg.get("ai_api_token") or cfg.get("coze_api_token")
    if not isinstance(token, str) or not token.strip():
        return {"ok": False, "error": "未填写授权码"}

    t = token.strip()
    # 先尝试解密（授权码模式）
    mc = get_machine_code()
    real_token = decrypt_license(mc, t)
    if real_token and real_token.startswith("pat_") and real_token.isascii():
        return {"ok": True, "error": ""}
    # 解密失败时，检查是否为直接输入的 API Key
    if t.startswith("pat_") and t.isascii():
        return {"ok": True, "error": ""}
    return {"ok": False, "error": "授权码无效或与本机码不匹配"}

def set_ai_token(token: str) -> None:
    cfg = load_config()
    t = (token or "").strip()
    cfg["ai_api_token"] = t
    cfg["coze_api_token"] = t
    save_config(cfg)


def get_coze_token() -> Optional[str]:
    return get_ai_token()


def set_coze_token(token: str) -> None:
    set_ai_token(token)


def get_profile() -> Dict[str, Any]:
    cfg = load_config()
    profile = cfg.get("profile")
    if isinstance(profile, dict):
        return profile
    return {}


def set_profile(profile: Dict[str, Any]) -> None:
    cfg = load_config()
    cfg["profile"] = profile if isinstance(profile, dict) else {}
    save_config(cfg)


def get_preferences() -> Dict[str, Any]:
    cfg = load_config()
    prefs = cfg.get("preferences")
    if isinstance(prefs, dict):
        return prefs
    return {}


def set_preferences(prefs: Dict[str, Any]) -> None:
    cfg = load_config()
    cfg["preferences"] = prefs if isinstance(prefs, dict) else {}
    save_config(cfg)


def _bot_profiles_path() -> str:
    return os.path.join(app_base_dir(), "builtin_bot_profiles.json")


def load_bot_profiles() -> list:
    base = app_base_dir()
    candidates = [
        os.path.join(base, "builtin_bot_profiles.json"),
        os.path.join(base, "_internal", "builtin_bot_profiles.json"),
    ]
    for path in candidates:
        try:
            if not os.path.exists(path):
                continue
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return [x for x in data if isinstance(x, dict)]
        except Exception:
            continue
    return []


def get_active_bot_profile_id() -> str:
    prefs = get_preferences()
    v = prefs.get("active_bot_profile")
    if isinstance(v, str) and v.strip():
        return v.strip()
    profiles = load_bot_profiles()
    if profiles:
        pid = (profiles[0].get("id") or "").strip()
        if pid:
            return pid
    return ""


def get_bot_profiles_meta() -> list:
    profiles = load_bot_profiles()
    out = []
    for p in profiles:
        pid = (p.get("id") or "").strip()
        name = (p.get("name") or "").strip()
        if pid:
            out.append({"id": pid, "name": name or pid})
    return out


def _get_active_bot_profile_values() -> Dict[str, Any]:
    pid = get_active_bot_profile_id()
    profiles = load_bot_profiles()
    for p in profiles:
        if (p.get("id") or "").strip() == pid:
            vals = p.get("values")
            if isinstance(vals, dict):
                return vals
            return {}
    return {}


def get_bot_profile_value(key: str) -> Optional[str]:
    k = (key or "").strip()
    if not k:
        return None
    vals = _get_active_bot_profile_values()
    v = vals.get(k)
    if isinstance(v, str) and v.strip():
        return v.strip()
    return None


def get_active_profile_slot() -> str:
    cfg = load_config()
    slot = cfg.get("active_profile_slot")
    if isinstance(slot, str) and slot.strip():
        return slot.strip()
    return "用户1"


def set_active_profile_slot(slot: str) -> None:
    s = (slot or "").strip() or "用户1"
    cfg = load_config()
    cfg["active_profile_slot"] = s
    save_config(cfg)


def get_profile_slot(slot: str) -> Dict[str, Any]:
    cfg = load_config()
    profiles = cfg.get("profiles")
    if isinstance(profiles, dict):
        p = profiles.get(slot)
        if isinstance(p, dict):
            return p

    legacy = cfg.get("profile")
    if isinstance(legacy, dict) and (slot or "").strip() in ("", "用户1"):
        return legacy
    return {}


def set_profile_slot(slot: str, profile: Dict[str, Any]) -> None:
    s = (slot or "").strip() or "用户1"
    cfg = load_config()
    profiles = cfg.get("profiles")
    if not isinstance(profiles, dict):
        profiles = {}
    profiles[s] = profile if isinstance(profile, dict) else {}
    cfg["profiles"] = profiles
    save_config(cfg)


def get_content_root() -> str:

    env_dir = os.environ.get("ZIMEITI_CONTENT_DIR")
    if env_dir and env_dir.strip():
        base = os.path.abspath(env_dir.strip())
        return base

    prefs = get_preferences()
    pref_dir = prefs.get("content_root")
    if isinstance(pref_dir, str) and pref_dir.strip():
        base = os.path.abspath(pref_dir.strip())
        os.makedirs(base, exist_ok=True)
        return base

    if is_commercial_mode():
        base = os.path.join(_config_dir(), "commercial", "爆款素材库")
        os.makedirs(base, exist_ok=True)
        return base

    frozen = getattr(sys, "frozen", False)
    if frozen:
        base_dir = os.path.dirname(sys.executable)
        project_root = os.path.abspath(os.path.join(base_dir, "..", "..", ".."))
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(base_dir, ".."))

    legacy_base = os.path.join(project_root, "内容", "爆款素材库")
    if os.path.exists(os.path.join(project_root, "内容")):
        base = legacy_base
    else:
        docs = os.path.join(os.path.expanduser("~"), "Documents")
        base = os.path.join(docs, "AI新媒体自动化工作台", "爆款素材库")
    os.makedirs(base, exist_ok=True)
    return base


def get_unsaved_root() -> str:
    if is_commercial_mode():
        base = os.path.join(_config_dir(), "commercial", "临时记录")
        os.makedirs(base, exist_ok=True)
        return base
    frozen = getattr(sys, "frozen", False)
    if frozen:
        base_dir = os.path.dirname(sys.executable)
        project_root = os.path.abspath(os.path.join(base_dir, "..", "..", ".."))
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(base_dir, ".."))

    legacy_base = os.path.join(project_root, "内容", "临时记录")
    if os.path.exists(os.path.join(project_root, "内容")):
        base = legacy_base
    else:
        docs = os.path.join(os.path.expanduser("~"), "Documents")
        base = os.path.join(docs, "AI新媒体自动化工作台", "临时记录")
    os.makedirs(base, exist_ok=True)
    return base


def _commercial_root() -> str:
    return os.path.join(_config_dir(), "commercial")


def ensure_commercial_factory_reset() -> None:
    if not is_commercial_mode():
        return
    root = _commercial_root()
    os.makedirs(root, exist_ok=True)
    marker = os.path.join(root, ".factory_reset_done")
    if os.path.exists(marker):
        return
    for rel in ("爆款素材库", "临时记录"):
        try:
            d = os.path.join(root, rel)
            if not os.path.exists(d):
                continue
            for dirpath, dirnames, filenames in os.walk(d):
                for fn in filenames:
                    try:
                        os.remove(os.path.join(dirpath, fn))
                    except Exception:
                        pass
        except Exception:
            continue
    try:
        with open(marker, "w", encoding="utf-8") as f:
            f.write("ok")
    except Exception:
        pass


def get_video_workflow_id() -> Optional[str]:
    prefs = get_preferences()
    v = prefs.get("ai_video_workflow_id") or prefs.get("video_workflow_id")
    if isinstance(v, str) and v.strip():
        return v.strip()
    return None


def get_image_workflow_id() -> Optional[str]:
    prefs = get_preferences()
    v = prefs.get("ai_image_workflow_id") or prefs.get("image_workflow_id")
    if isinstance(v, str) and v.strip():
        return v.strip()
    return None


def get_coze_bot_id(platform_key: str) -> Optional[str]:
    key = (platform_key or "").strip().lower()

    def _valid_id(v: Any) -> Optional[str]:
        if not isinstance(v, str):
            return None
        s = v.strip()
        if not s:
            return None
        if not s.isdigit():
            return None
        if len(s) < 12:
            return None
        return s

    # 1. 首先尝试从只读/硬编码文件中获取
    if key in ("image_prompt", "imageprompt", "imgprompt", "图生图", "图生图提示词"):
        rv = get_bot_id_value("image_prompt")
        vrv = _valid_id(rv)
        if vrv:
            return vrv
    elif key in ("video_prompt", "videoprompt", "图转提示词", "视频提示词"):
        rv = get_bot_id_value("video_prompt")
        vrv = _valid_id(rv)
        if vrv:
            return vrv
    elif key in ("xhs", "xiaohongshu", "小红书"):
        rv = get_bot_id_value("xhs")
        vrv = _valid_id(rv)
        if vrv:
            return vrv
    elif key in ("douyin", "抖音"):
        rv = get_bot_id_value("douyin")
        vrv = _valid_id(rv)
        if vrv:
            return vrv
    else:
        for k in ("douyin", "xhs"):
            rv = get_bot_id_value(k)
            vrv = _valid_id(rv)
            if vrv:
                return vrv

    # 2. 如果文件里没有，再从用户的自定义 preferences 里获取
    prefs = get_preferences()
    if key in ("image_prompt", "imageprompt", "imgprompt", "图生图", "图生图提示词"):
        v = (
            prefs.get("ai_bot_id_image_prompt")
            or prefs.get("coze_bot_id_image_prompt")
            or prefs.get("ai_workflow_id_image_prompt")
            or prefs.get("coze_bot_id_image")
        )
    elif key in ("video_prompt", "videoprompt", "图转提示词", "视频提示词"):
        v = (
            prefs.get("ai_bot_id_video_prompt")
            or prefs.get("coze_bot_id_video_prompt")
            or prefs.get("ai_workflow_id_video_prompt")
            or prefs.get("coze_bot_id_video")
        )
    elif key in ("xhs", "xiaohongshu", "小红书"):
        v = prefs.get("ai_workflow_id_xhs") or prefs.get("coze_bot_id_xhs")
    elif key in ("douyin", "抖音"):
        v = prefs.get("ai_workflow_id_douyin") or prefs.get("coze_bot_id_douyin")
    else:
        v = (
            prefs.get("ai_bot_id_default")
            or prefs.get("ai_workflow_id_default")
            or prefs.get("ai_workflow_id_douyin")
            or prefs.get("ai_workflow_id_xhs")
            or prefs.get("coze_bot_id_default")
            or prefs.get("coze_bot_id_douyin")
            or prefs.get("coze_bot_id_xhs")
        )
    vv = _valid_id(v)
    if vv:
        return vv

    # 3. 最后尝试从内置 profile_values 里获取
    if key in ("image_prompt", "imageprompt", "imgprompt", "图生图", "图生图提示词"):
        bv = get_bot_profile_value("ai_bot_id_image_prompt")
        vbv = _valid_id(bv)
        if vbv:
            return vbv
    elif key in ("video_prompt", "videoprompt", "图转提示词", "视频提示词"):
        bv = get_bot_profile_value("ai_bot_id_video_prompt")
        vbv = _valid_id(bv)
        if vbv:
            return vbv
    elif key in ("xhs", "xiaohongshu", "小红书"):
        bv = get_bot_profile_value("ai_workflow_id_xhs")
        vbv = _valid_id(bv)
        if vbv:
            return vbv
    elif key in ("douyin", "抖音"):
        bv = get_bot_profile_value("ai_workflow_id_douyin")
        vbv = _valid_id(bv)
        if vbv:
            return vbv
    else:
        for k in ("ai_bot_id_default", "ai_workflow_id_default", "ai_workflow_id_douyin", "ai_workflow_id_xhs"):
            bv = get_bot_profile_value(k)
            vbv = _valid_id(bv)
            if vbv:
                return vbv

    return None


def get_bot_id_value(key: str) -> Optional[str]:
    k = (key or "").strip().lower()
    m = load_readonly_botid_map()
    v = m.get(k)
    if isinstance(v, str) and v.strip():
        return v.strip()
    return None


def set_coze_bot_ids(bot_id_douyin: str = "", bot_id_xhs: str = "", bot_id_default: str = "") -> None:
    prefs = get_preferences()
    if isinstance(bot_id_douyin, str):
        v = bot_id_douyin.strip()
        prefs["ai_workflow_id_douyin"] = v
        prefs["coze_bot_id_douyin"] = v
    if isinstance(bot_id_xhs, str):
        v = bot_id_xhs.strip()
        prefs["ai_workflow_id_xhs"] = v
        prefs["coze_bot_id_xhs"] = v
    if isinstance(bot_id_default, str):
        v = bot_id_default.strip()
        prefs["ai_workflow_id_default"] = v
        prefs["coze_bot_id_default"] = v
    set_preferences(prefs)

