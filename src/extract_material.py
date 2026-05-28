import requests
from bs4 import BeautifulSoup
import sys
import os
import time
import re
import json
import urllib.parse
import html as _html
import settings

def get_headers():
    return {
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 13_2_3 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.0.3 Mobile/15E148 Safari/604.1",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9"
    }

def clean_filename(title):
    return re.sub(r'[\\/*?:"<>|]', "", title)[:50]


def _collect_str_values(obj, keys):
    found = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys and isinstance(v, str) and v.strip():
                found.append(v.strip())
            found.extend(_collect_str_values(v, keys))
    elif isinstance(obj, list):
        for it in obj:
            found.extend(_collect_str_values(it, keys))
    return found


def _extract_script_json(html_text: str, script_id: str):
    m = re.search(rf'<script[^>]+id="{re.escape(script_id)}"[^>]*>(.*?)</script>', html_text, flags=re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    raw = m.group(1).strip()
    if not raw:
        return None
    raw = _html.unescape(raw)
    try:
        return json.loads(raw)
    except Exception:
        return None


def _extract_douyin_render_data(html_text: str):
    m = re.search(r'<script[^>]+id="RENDER_DATA"[^>]*>(.*?)</script>', html_text, flags=re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    raw = m.group(1).strip()
    if not raw:
        return None
    raw = _html.unescape(raw)
    try:
        decoded = urllib.parse.unquote(raw)
        return json.loads(decoded)
    except Exception:
        return None


def _parse_douyin_page(html_text: str):
    title = ""
    desc = ""

    data = _extract_douyin_render_data(html_text)
    if isinstance(data, dict):
        desc_candidates = _collect_str_values(data, {"desc", "description", "content", "text"})
        title_candidates = _collect_str_values(data, {"title"})
        if desc_candidates:
            desc = max(desc_candidates, key=len)
        if title_candidates:
            title = max(title_candidates, key=len)

    if not title:
        try:
            soup = BeautifulSoup(html_text, 'html.parser')
            title = soup.title.string if soup.title else ""
        except Exception:
            title = ""

    if not desc:
        try:
            soup = BeautifulSoup(html_text, 'html.parser')
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc:
                desc = meta_desc.get('content', '') or ""
        except Exception:
            desc = ""

    return (title or "").strip(), (desc or "").strip()


def _parse_xhs_page(html_text: str):
    title = ""
    desc = ""

    data = _extract_script_json(html_text, "__NEXT_DATA__")
    if isinstance(data, dict):
        desc_candidates = _collect_str_values(data, {"desc", "description", "content", "text"})
        title_candidates = _collect_str_values(data, {"title", "name"})
        if desc_candidates:
            desc = max(desc_candidates, key=len)
        if title_candidates:
            title = max(title_candidates, key=len)

    if not title:
        try:
            soup = BeautifulSoup(html_text, 'html.parser')
            og_title = soup.find('meta', property='og:title')
            title = og_title.get('content', '') if og_title else (soup.title.string if soup.title else "")
            title = (title or "").replace(" - 小红书", "").strip()
        except Exception:
            title = ""

    if not desc:
        try:
            soup = BeautifulSoup(html_text, 'html.parser')
            og_desc = soup.find('meta', property='og:description')
            if og_desc:
                desc = og_desc.get('content', '') or ""
            if not desc:
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                if meta_desc:
                    desc = meta_desc.get('content', '') or ""
        except Exception:
            desc = ""

    return (title or "").strip(), (desc or "").strip()

import warnings

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

try:
    import whisper
    # 忽略 Whisper 的一些警告
    warnings.filterwarnings("ignore")
except ImportError:
    whisper = None

def download_video_and_extract_audio(url, output_dir="temp_video"):
    """
    使用 yt-dlp 下载视频并提取音频
    """
    if yt_dlp is None:
        print("yt-dlp 未安装，无法下载视频")
        return None, None, None
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f'{output_dir}/%(id)s.%(ext)s',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': True,
        'no_warnings': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            video_id = info['id']
            title = info.get('title', 'Unknown Title')
            desc = info.get('description', '')
            audio_path = os.path.join(output_dir, f"{video_id}.mp3")
            return title, desc, audio_path
    except Exception as e:
        print(f"下载失败: {e}")
        return None, None, None

def transcribe_audio(audio_path):
    """
    使用 OpenAI Whisper 模型转录音频
    """
    if whisper is None:
        print("Whisper 未安装，无法转录音频")
        return None
    try:
        print("正在加载 Whisper 模型 (base)... 这可能需要一点时间...")
        model = whisper.load_model("base") # 使用 base 模型，速度快且准确率尚可
        print("正在转录音频...")
        result = model.transcribe(audio_path)
        return result["text"]
    except Exception as e:
        print(f"转录失败: {e}")
        return None

def extract_douyin(url):
    """提取抖音内容：直接回退到网页解析，不再使用命令行输出"""
    title, desc, audio_path = None, None, None

    # 如果下载失败（例如因为需要 Cookie），使用网页解析回退
    if not audio_path:
        try:
            session = requests.Session()
            resp = session.get(url, headers=get_headers(), allow_redirects=True)
            fallback_title, fallback_desc = _parse_douyin_page(resp.text)
            if not fallback_title:
                fallback_title = "无标题"
            if not fallback_desc:
                fallback_desc = "(注意：由于抖音反爬限制未能提取正文，仅获取到标题。)"
            else:
                fallback_desc += "\n\n(注意：由于抖音反爬限制未能提取逐字稿，仅提取了页面可见信息。)"
            return fallback_title, fallback_desc
        except Exception as e:
            return None, f"抓取失败: {e}"

    full_text = transcribe_audio(audio_path)
    try:
        os.remove(audio_path)
    except:
        pass

    if full_text:
        final_content = f"【视频简介】\n{desc}\n\n【逐字稿文案】\n{full_text}"
        return title, final_content

    return title, desc

def extract_xiaohongshu(url):
    """提取小红书内容：直接回退到网页解析"""
    title, desc, audio_path = None, None, None

    if audio_path:
        full_text = transcribe_audio(audio_path)
        try:
            os.remove(audio_path)
        except:
            pass

        if full_text:
            final_content = f"【视频简介】\n{desc}\n\n【逐字稿文案】\n{full_text}"
            return title, final_content

    # 回退逻辑
    try:
        session = requests.Session()
        headers = get_headers()
        resp = session.get(url, headers=headers, allow_redirects=True)
        title, desc = _parse_xhs_page(resp.text)
        if not title:
            title = "无标题"
        if not desc:
            desc = "(注意：未能获取到小红书正文内容，可能需要登录/Cookie或页面为动态加载。)"
        else:
            desc += "\n\n(注意：可能只提取到了部分页面可见信息，动态加载或长文内容可能缺失。)"
        return title, desc
    except Exception as e:
        return None, f"抓取失败: {e}"

import datetime

def get_storage_path():
    """获取按月、周分类的存储路径"""
    now = datetime.datetime.now()
    year_month = now.strftime("%Y年%m月")
    
    first_day = now.replace(day=1)
    dom = now.day
    first_day_weekday = first_day.weekday()
    week_of_month = (dom + first_day_weekday - 1) // 7 + 1
    
    week_folder = f"第{week_of_month}周"
    
    save_dir = os.path.join(settings.get_content_root(), year_month, week_folder)
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
        
    return save_dir

def save_content(url, content: str, title: str, platform_name: str, saved: bool = True):
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    safe_title = clean_filename(title)
    prefix = "已保存" if saved else "未保存"
    filename = f"{timestamp}_{prefix}_{platform_name}_{safe_title}.txt"

    save_dir = get_storage_path() if saved else settings.get_unsaved_root()
    os.makedirs(save_dir, exist_ok=True)

    filepath = os.path.join(save_dir, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(f"创建时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"来源: {url}\n")
        f.write(f"平台: {platform_name}\n")
        f.write(f"保存: {'是' if saved else '否'}\n")
        f.write("-" * 20 + "\n")
        f.write(content)

    return filepath


def _detect_platform(url: str) -> str:
    if "douyin" in url:
        return "抖音"
    if "xiaohongshu" in url or "xhslink" in url:
        return "小红书"
    return "未知"


def save_original(url: str, title: str, content: str, saved: bool = True):
    plat = _detect_platform(url)
    return save_content(url, content, title or "无标题", plat, saved=saved)


def save_content_legacy(url):
    if "douyin" in url:
        result = extract_douyin(url)
        platform_name = "抖音"
    elif "xiaohongshu" in url or "xhslink" in url:
        result = extract_xiaohongshu(url)
        platform_name = "小红书"
    else:
        print("不支持的链接类型，仅支持抖音或小红书")
        return

    if not result or not result[0]:
        print(f"抓取失败: {result[1] if result else '未知错误'}")
        return

    title, content = result

    filepath = save_content(url, content, title, platform_name, saved=True)
    print(f"内容已保存到: {filepath}")
    print(f"提取内容如下:\n标题: {title}\n内容: {content}")

# 将提取和保存功能独立出来，方便我直接调用
def process_url(url):
    """
    专门为大模型提供的一个入口函数：提取链接内容并返回
    """
    if "douyin" in url:
        return extract_douyin(url)
    elif "xiaohongshu" in url or "xhslink" in url:
        return extract_xiaohongshu(url)
    else:
        return None, "不支持的链接类型"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("请提供链接作为参数")
    else:
        url = sys.argv[1]
        save_content_legacy(url)
