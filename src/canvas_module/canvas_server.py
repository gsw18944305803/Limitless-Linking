"""
Canvas 裂变画布 — Python 后端代理
复用 GPT Image 模块的 apimart.ai API Key，不新增配置项
"""

import json
import os
import time
import threading
import base64
import logging
from typing import Optional

import subprocess
import tempfile
import requests


def _load_canvas_prompts():
    """加载 canvas_prompts.json，文件不存在时返回默认内置模板"""
    default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "canvas_prompts.json")
    builtin = {
        "templates": {
            "txt2img": {
                "name": "文生图",
                "api": "images.generations",
                "params": ["prompt", "size", "quality", "n"],
                "defaults": {"size": "1024x1024", "quality": "standard", "n": 1},
            },
            "img2img": {
                "name": "裂变变体",
                "api": "images.edits",
                "params": ["image", "prompt", "n"],
                "defaults": {"n": 4},
            },
            "remove_bg": {
                "name": "去背景",
                "api": "images.edits",
                "params": ["image"],
                "defaults": {},
            },
            "outpaint": {
                "name": "一键扩图",
                "api": "images.edits",
                "params": ["image", "direction"],
                "defaults": {"direction": "all"},
            },
            "img2video": {
                "name": "图转视频",
                "api": "seedance.video",
                "params": ["image", "duration", "style"],
                "defaults": {"duration": "4s", "style": "smooth"},
            },
        }
    }
    try:
        if os.path.exists(default_path):
            with open(default_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict) and "templates" in loaded:
                return loaded
    except Exception:
        pass
    return builtin


CANVAS_PROMPTS = _load_canvas_prompts()


class CanvasApi:
    """Canvas 画布的 Python 后端代理，通过 pywebview JS Bridge 暴露给前端"""

    def __init__(self, get_gpt_config_fn, log_fn=None):
        self._get_gpt_config = get_gpt_config_fn
        self._log = log_fn or (lambda *a, **kw: None)
        self._tasks: dict[str, dict] = {}
        self._lock = threading.Lock()

    def _update_task(self, task_id: str, **kwargs):
        with self._lock:
            task = self._tasks.get(task_id, {})
            task.update(kwargs)
            task["_updated"] = time.time()
            self._tasks[task_id] = task

    def get_templates(self):
        """获取所有生成模板定义"""
        return {"ok": True, "templates": CANVAS_PROMPTS.get("templates", {})}

    def get_progress(self, task_id: str):
        """查询任务进度（前端轮询用）"""
        task = self._tasks.get(task_id)
        if not task:
            return {"ok": False, "error": "任务不存在"}
        return {"ok": True, "task": task}

    def canvas_upload_file(self, file_path: str):
        """上传本地文件，返回 base64 数据和 MIME 类型（前端预览）"""
        if not file_path or not os.path.exists(file_path):
            return {"ok": False, "error": "文件不存在"}

        try:
            ext = os.path.splitext(file_path)[1].lower()
            mime_map = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
                ".gif": "image/gif",
                ".bmp": "image/bmp",
                ".mp4": "video/mp4",
                ".mov": "video/quicktime",
                ".avi": "video/x-msvideo",
                ".webm": "video/webm",
            }
            mime = mime_map.get(ext, "application/octet-stream")

            with open(file_path, "rb") as f:
                data = base64.b64encode(f.read()).decode("utf-8")

            return {
                "ok": True,
                "file_path": file_path,
                "filename": os.path.basename(file_path),
                "mime": mime,
                "data_url": f"data:{mime};base64,{data}",
                "type": "image" if mime.startswith("image/") else "video",
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def canvas_storyboard(self, file_path: str):
        """
        视频 → 十六宫格分镜图。
        使用 FFmpeg 均匀抽取 16 帧，拼成 4×4 宫格 PNG。
        支持文件路径或 data URL（data:video/...;base64,...）。
        返回 base64 data URL。
        """
        ffmpeg_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "ffmpeg", "bin"
        )
        ffmpeg = os.path.join(ffmpeg_dir, "ffmpeg.exe")
        ffprobe = os.path.join(ffmpeg_dir, "ffprobe.exe")

        if not os.path.exists(ffmpeg) or not os.path.exists(ffprobe):
            return {"ok": False, "error": "FFmpeg 未安装，请检查 canvas_module/ffmpeg/bin/"}

        tmp_input = None
        try:
            # 判断是 data URL 还是文件路径
            if file_path and file_path.startswith("data:"):
                # data URL → 解码到临时文件
                header, b64 = file_path.split(",", 1)
                video_data = base64.b64decode(b64)
                ext = ".mp4"
                if "video/quicktime" in header:
                    ext = ".mov"
                elif "video/webm" in header:
                    ext = ".webm"
                elif "video/x-msvideo" in header:
                    ext = ".avi"
                tmpdir = tempfile.gettempdir()
                tmp_input = os.path.join(tmpdir, f"canvas_video_input_{int(time.time())}{ext}")
                with open(tmp_input, "wb") as f:
                    f.write(video_data)
                source_path = tmp_input
            elif file_path and os.path.exists(file_path):
                source_path = file_path
            else:
                return {"ok": False, "error": "视频文件不存在"}

            # 获取视频时长
            probe = subprocess.run(
                [ffprobe, "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=nw=1:nk=1", source_path],
                capture_output=True, text=True, timeout=30
            )
            duration = float(probe.stdout.strip())
            if duration <= 0:
                return {"ok": False, "error": "无法读取视频时长"}

            # 略微提高抽取率，保证 tile filter 至少拿到 16 帧
            # （浮点取整可能导致 fps 过滤器少产 1 帧，导致 tile 挂起等不到第 16 帧）
            fps = 17.0 / duration  # 产出 ~17 帧，tile 截取前 16 帧

            tmpdir = tempfile.gettempdir()
            out_name = f"canvas_storyboard_{int(time.time())}.png"
            out_path = os.path.join(tmpdir, out_name)

            result = subprocess.run(
                [ffmpeg, "-hide_banner", "-loglevel", "warning", "-y",
                 "-i", source_path,
                 "-vf", f"fps={fps},scale=1024:-1,tile=4x4:nb_frames=16:padding=12:margin=16",
                 "-frames:v", "1", "-update", "1", out_path],
                capture_output=True, text=True, timeout=120
            )

            if not os.path.exists(out_path):
                err_detail = result.stderr.strip()[-300:] if result.stderr else "未知错误"
                return {"ok": False, "error": f"分镜生成失败: {err_detail}"}

            # 读取并返回 base64
            with open(out_path, "rb") as f:
                data = base64.b64encode(f.read()).decode("utf-8")

            try:
                os.remove(out_path)
            except Exception:
                pass

            return {
                "ok": True,
                "image": f"data:image/png;base64,{data}",
                "filename": out_name,
            }
        except Exception as e:
            return {"ok": False, "error": f"分镜异常: {str(e)}"}
        finally:
            if tmp_input and os.path.exists(tmp_input):
                try:
                    os.remove(tmp_input)
                except Exception:
                    pass

    def _session(self):
        """创建不使用系统代理的 requests session"""
        s = requests.Session()
        s.trust_env = False
        return s

    def _build_headers(self, api_key: str):
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Cache-Control": "no-store, no-cache, max-age=0",
        }

    def _poll_task_result(self, base_url: str, api_key: str, task_id: str, max_attempts: int = 30, canvas_tid: str = ""):
        """轮询异步任务结果，每 3 秒一次"""
        poll_url = f"{base_url.rstrip('/')}/tasks/{task_id}"
        headers = self._build_headers(api_key)
        for attempt in range(max_attempts):
            time.sleep(3)
            if canvas_tid:
                self._update_task(canvas_tid, stage="generating",
                                  progress=min(30 + int(60 * (attempt + 1) / max_attempts), 90),
                                  message=f"AI 生成中 ({attempt + 1}/{max_attempts})...")
            try:
                resp = self._session().get(poll_url, headers=headers, timeout=15)
                if resp.status_code != 200:
                    self._log("canvas", "poll_status", f"轮询 {attempt+1}/{max_attempts} HTTP {resp.status_code}")
                    continue
                payload = resp.json()
            except Exception as e:
                self._log("canvas", "poll_error", f"轮询 {attempt+1}/{max_attempts}: {e}")
                continue

            poll_data = payload.get("data")
            if not poll_data:
                continue

            status = poll_data.get("status")
            self._log("canvas", "poll_status", f"轮询 {attempt+1}/{max_attempts} status={status}")
            if status in ("submitted", "pending", "processing", None):
                continue
            if status != "completed":
                continue

            result = poll_data.get("result", {})
            result_images = result.get("images", [])
            if not result_images:
                continue

            images = []
            for img in result_images:
                if "b64_json" in img:
                    images.append(f"data:image/png;base64,{img['b64_json']}")
                elif "url" in img:
                    img_url = img["url"]
                    if isinstance(img_url, list):
                        img_url = img_url[0] if img_url else ""
                    if img_url:
                        try:
                            img_resp = self._session().get(img_url, timeout=60)
                            if img_resp.status_code == 200:
                                b64 = base64.b64encode(img_resp.content).decode("utf-8")
                                images.append(f"data:image/png;base64,{b64}")
                            else:
                                images.append(img_url)
                        except Exception as e:
                            self._log("canvas", "image_download", f"下载图片异常: {e}")
                            images.append(img_url)

            if images:
                self._log("canvas", "poll_done", f"轮询成功 {len(images)} 张")
                return {"ok": True, "images": images}

        return {"ok": False, "error": f"任务 {task_id} 轮询超时"}

    def _handle_api_response(self, result: dict, base_url: str, api_key: str, canvas_tid: str = ""):
        """处理 API 响应：同步模式直接提取图片，异步模式则轮询"""
        data = result.get("data", [])
        if not data:
            return {"ok": True, "images": []}

        first = data[0]
        if first.get("status") == "submitted" and first.get("task_id"):
            self._log("canvas", "async_detect", f"异步模式 task_id={first['task_id']}")
            return self._poll_task_result(base_url, api_key, first["task_id"], canvas_tid=canvas_tid)

        # 同步模式
        images = self._extract_images_from_response(result)
        return {"ok": True, "images": images}

    def _call_apimart_images_generations(self, base_url: str, api_key: str, params: dict, canvas_tid: str = ""):
        url = f"{base_url.rstrip('/')}/images/generations"
        body = {
            "model": params.get("model", "gpt-image-2"),
            "prompt": params["prompt"],
            "size": params.get("size", "1024x1024"),
            "output_format": "png",
            "moderation": "auto",
        }
        if not params.get("codex_cli"):
            body["quality"] = params.get("quality", "standard")
        if params.get("n", 1) > 1:
            body["n"] = params["n"]

        ref_img = params.get("image") or params.get("reference_image")
        if ref_img:
            body["image"] = ref_img
            ref_count = len(ref_img) if isinstance(ref_img, list) else 1
            self._log("canvas", "api_call", f"POST images/generations prompt_len={len(params.get('prompt',''))} ref_images={ref_count}")

        resp = self._session().post(
            url,
            headers=self._build_headers(api_key),
            json=body,
            timeout=120,
        )
        if resp.status_code != 200:
            return {"ok": False, "error": f"API 错误 ({resp.status_code}): {resp.text[:300]}"}
        result = resp.json()
        return self._handle_api_response(result, base_url, api_key, canvas_tid)

    def _call_apimart_images_edits(self, base_url: str, api_key: str, params: dict, canvas_tid: str = ""):
        url = f"{base_url.rstrip('/')}/images/edits"
        body = {
            "model": params.get("model", "gpt-image-2"),
            "prompt": params.get("prompt", ""),
            "image": params["image"],
            "size": params.get("size", "1024x1024"),
            "output_format": "png",
            "moderation": "auto",
        }
        if not params.get("codex_cli"):
            body["quality"] = params.get("quality", "standard")
        if params.get("n", 1) > 1:
            body["n"] = params["n"]

        resp = self._session().post(
            url,
            headers=self._build_headers(api_key),
            json=body,
            timeout=120,
        )
        if resp.status_code != 200:
            return {"ok": False, "error": f"API 错误 ({resp.status_code}): {resp.text[:300]}"}
        result = resp.json()
        return self._handle_api_response(result, base_url, api_key, canvas_tid)

    def _extract_images_from_response(self, result: dict):
        """同步模式：从响应 data 中提取 b64_json 或 url"""
        images = []
        for item in result.get("data", []):
            if "b64_json" in item:
                images.append(f"data:image/png;base64,{item['b64_json']}")
            elif "url" in item:
                img_url = item["url"]
                try:
                    img_resp = self._session().get(img_url, timeout=60)
                    if img_resp.status_code == 200:
                        b64 = base64.b64encode(img_resp.content).decode("utf-8")
                        images.append(f"data:image/png;base64,{b64}")
                    else:
                        self._log("canvas", "image_download", f"下载图片失败: {img_resp.status_code}")
                        images.append(img_url)
                except Exception as e:
                    self._log("canvas", "image_download", f"下载图片异常: {e}")
                    images.append(img_url)
        return images

    def generate(self, template: str, params: dict, task_id: str = ""):
        """
        核心生成方法，前端调用。

        template: txt2img | img2img | remove_bg | outpaint | img2video
        params: { prompt, image?, n?, size?, ... }
        """
        cfg = self._get_gpt_config()
        base_url = cfg.get("base_url", "https://api.apimart.ai/v1")
        api_key = cfg.get("api_key", "")

        if not api_key:
            return {"ok": False, "error": "未配置 apimart.ai API Key，请先在 GPT Image 设置中配置。"}

        tid = task_id or f"canvas_{int(time.time() * 1000)}"
        self._update_task(tid, stage="start", progress=0, message="开始生成...")

        templates = CANVAS_PROMPTS.get("templates", {})
        tpl = templates.get(template)
        if not tpl:
            return {"ok": False, "error": f"未知模板: {template}"}

        # 将 config 中的 codex_cli 传入 params，与 GPT Image 行为一致
        if cfg.get("codex_cli"):
            params["codex_cli"] = True

        try:
            if tpl["api"] == "images.generations":
                self._update_task(tid, stage="generating", progress=10, message="正在提交 AI 生成...")
                result = self._call_apimart_images_generations(base_url, api_key, params, canvas_tid=tid)
            elif tpl["api"] == "images.edits":
                self._update_task(tid, stage="editing", progress=10, message="正在提交 AI 编辑...")
                result = self._call_apimart_images_edits(base_url, api_key, params, canvas_tid=tid)
            elif tpl["api"] == "seedance.video":
                self._update_task(tid, stage="pending", progress=20, message="Seedance API 预留，暂未接入")
                result = {"ok": False, "error": "Seedance API 暂未接入"}
            else:
                result = {"ok": False, "error": f"不支持的 API: {tpl['api']}"}

            if result.get("ok"):
                self._update_task(tid, stage="done", progress=100, message="生成完成")
                self._log("canvas", "generate", f"生成成功: {template}", {"n": len(result.get("images", []))})
                result["task_id"] = tid
            else:
                self._update_task(tid, stage="error", progress=0, message=result.get("error", "未知错误"))
                result["task_id"] = tid

            return result
        except Exception as e:
            err_msg = str(e)
            self._update_task(tid, stage="error", progress=0, message=err_msg)
            self._log("canvas", "generate_error", f"生成失败: {template}", {"error": err_msg})
            return {"ok": False, "error": err_msg, "task_id": tid}

    def fission(self, image_data_url: str, prompt: str, count: int = 4, task_id: str = ""):
        """
        裂变变体：基于一张图生成多个变体。
        底层调用 images/edits，用不同 seed 实现多样性。
        """
        import random

        tid = task_id or f"fission_{int(time.time() * 1000)}"
        self._update_task(tid, stage="start", progress=0, message=f"准备裂变 {count} 张...")

        cfg = self._get_gpt_config()
        base_url = cfg.get("base_url", "https://api.apimart.ai/v1")
        api_key = cfg.get("api_key", "")

        if not api_key:
            return {"ok": False, "error": "未配置 apimart.ai API Key"}

        all_images = []
        for i in range(count):
            self._update_task(tid, stage="generating", progress=int(30 + 60 * (i / count)),
                            message=f"裂变中 ({i + 1}/{count})...")

            params = {
                "image": image_data_url,
                "prompt": prompt or "生成变体，保持构图稍作变化",
                "n": 1,
                "size": "1024x1024",
            }
            result = self._call_apimart_images_edits(base_url, api_key, params)
            if result.get("ok"):
                all_images.extend(result.get("images", []))
            else:
                # 单张失败不阻断整体，记录错误
                all_images.append(None)

        successful = [img for img in all_images if img is not None]
        self._update_task(tid, stage="done", progress=100,
                        message=f"裂变完成 {len(successful)}/{count}")
        self._log("canvas", "fission", f"裂变: {len(successful)}/{count} 成功")

        return {"ok": True, "images": all_images, "count": count, "successful": len(successful), "task_id": tid}
