# 无限链接 V5.0 — Canvas 裂变画布版

> 基于 V4.0 架构，新增 **Canvas 裂变画布**模块，提供无限画布 + AI 生成 + 裂变变体的可视化创作体验。

![Python](https://img.shields.io/badge/Python-3.12-blue) ![React](https://img.shields.io/badge/React-19-61dafb) ![TypeScript](https://img.shields.io/badge/TypeScript-5.x-3178c6) ![PyInstaller](https://img.shields.io/badge/PyInstaller-6.19-green) ![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)

---

## 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [目录结构](#目录结构)
- [快速开始（源码开发）](#快速开始源码开发)
- [快速开始（直接使用）](#快速开始直接使用)
- [开发指南](#开发指南)
- [技术栈](#技术栈)
- [模块说明](#模块说明)
- [版本历史](#版本历史)

---

## 项目简介

**无限链接** 是一款基于 AI 的内容创作与裂变工具，支持从小红书/抖音等平台提取素材 → AI 改写/仿写/生图 → Canvas 画布可视化创作的全链路工作流。

V5.0 在 V4.0（链接改写、GPT Image 生图、家纺 AI 摄影）基础上，新增 **Canvas 裂变画布** 模块，作为独立主导航项，提供：

- **无限画布**：基于 React Flow 的无限缩放/平移画布
- **AI 生图**：在画布中通过 Prompt 弹窗直接调用 AI 生成图片
- **节点裂变**：选中图片节点 → 右键裂变 → img2img 变体生成，自动扇形排列 + 连线
- **多类型节点**：图片、视频、Prompt、便签四种节点类型
- **本地上传**：拖拽或工具栏上传图片/视频到画布

---

## 功能特性

### 内容创作（V3.0 / V4.0 延续）

| 功能 | 描述 |
|------|------|
| 链接提取 | 自动解析小红书/抖音链接，提取原文内容 |
| AI 仿写 | 基于 Coze API 的内容仿写，支持多种平台风格（小红书图文/口播、抖音口播、朋友圈、公众号） |
| 人设画像 | 自定义作者人设，仿写时自动代入风格 |
| GPT Image 生图 | 基于 apimart.ai API 的 AI 生图（文生图/图生图/扩图/变体） |
| 家纺 AI 摄影 | 面向家纺行业的 AI 摄影工作流（文生图/图生图/模特换装/场景搭设） |
| 收藏夹管理 | 收藏常用素材/提示词 |
| 素材库 | 自动管理爆款素材库 |

### Canvas 裂变画布（V5.0 新增）

| 功能 | 描述 |
|------|------|
| 无限画布 | 缩放/平移，基于 React Flow |
| Prompt 弹窗 | 双击画布空白处 → 弹窗填写提示词 → AI 生图 |
| 本地上传 | 拖拽文件到画布 / 工具栏上传 → 图片/视频节点 |
| 节点裂变 | 选中节点 → 右键操作 → 新节点自动连线 |
| 图片节点 | AI 生成 / 本地上传 / 视频截帧；支持裂变变体、转视频、去背景、扩图、提取提示词 |
| 视频节点 | 本地上传；支持截首帧、提取提示词、预览播放 |
| Prompt 节点 | 用户填写；支持编辑、复制、设为默认 |
| 便签节点 | 自由添加文字便签 |
| 裂变扇形布局 | img2img 变体自动扇形排列 + 连线到源节点 |
| 并发调用 | 裂变时并发调用 apimart.ai，逐个更新结果 |

---

## 目录结构

```
无限链接 V5.0/
│
├── README.md                          # 本文件
├── .gitignore                         # Git 忽略规则
├── 启动无限链接V5.0.bat               # 开发环境启动脚本
│
├── src/                               # 源代码（开发用）
│   ├── native_client_app.py           # 主入口（pywebview 桌面外壳）
│   ├── call_coze.py                   # Coze API 调用模块
│   ├── extract_material.py            # 素材提取模块
│   ├── settings.py                    # 配置管理模块
│   ├── requirements.txt               # Python 依赖
│   │
│   ├── canvas_module/                 # Canvas 裂变画布模块（V5.0 新增）
│   │   ├── __init__.py
│   │   ├── canvas_server.py           # Canvas 后端 API（apimart.ai 代理）
│   │   ├── canvas_prompts.json        # Canvas 模块提示词配置
│   │   ├── canvas_ui/                 # Canvas React 前端源码
│   │   │   ├── src/                   # TypeScript/React 源码
│   │   │   │   ├── App.tsx           # 根组件
│   │   │   │   ├── Canvas.tsx        # 画布主组件（React Flow）
│   │   │   │   ├── main.tsx          # 入口
│   │   │   │   ├── index.css         # 样式
│   │   │   │   ├── types.ts          # 类型定义
│   │   │   │   ├── api/canvasApi.ts          # 后端 API 调用
│   │   │   │   ├── store/canvasStore.ts      # Zustand 状态管理
│   │   │   │   ├── components/               # UI 组件
│   │   │   │   │   ├── Lightbox.tsx
│   │   │   │   │   ├── LoadProjectModal.tsx
│   │   │   │   │   ├── PromptModal.tsx
│   │   │   │   │   ├── SaveProjectModal.tsx
│   │   │   │   │   ├── SelectionToolbar.tsx
│   │   │   │   │   └── Toolbar.tsx
│   │   │   │   ├── edges/BranchEdge.tsx      # 裂变关系边
│   │   │   │   ├── menus/NodeContextMenu.tsx  # 右键菜单
│   │   │   │   └── nodes/                   # 自定义节点
│   │   │   │       ├── ImageNode.tsx
│   │   │   │       ├── NoteNode.tsx
│   │   │   │       ├── PromptNode.tsx
│   │   │   │       └── VideoNode.tsx
│   │   │   ├── index.html
│   │   │   ├── package.json
│   │   │   ├── package-lock.json
│   │   │   ├── vite.config.ts
│   │   │   ├── tsconfig.json
│   │   │   ├── tailwind.config.js
│   │   │   └── postcss.config.js
│   │   └── ffmpeg/
│   │       └── bin/
│   │           ├── ffmpeg.exe
│   │           └── ffprobe.exe
│   │
│   ├── modules/                       # 构建好的前端资源
│   │   ├── canvas_ui/                # Canvas UI 构建产物
│   │   ├── huafang_ui/               # 家纺 AI 摄影 UI 构建产物
│   │   └── gpt_image_ui/             # GPT Image UI 构建产物
│   │
│   └── ui/                           # 原生 UI
│       └── index.html
│
├── dist/                              # 发布版（直接使用）
│   ├── 无限链接 V5.0.exe             # PyInstaller 打包的可执行文件
│   ├── 启动.bat                       # 发布版启动脚本（自动检测 WebView2）
│   └── config/                        # 运行时配置
│       ├── config.json                # 主配置（API Key、用户画像等）
│       └── commercial/                # 商业版配置/素材库
│           ├── .factory_reset_done
│           └── 爆款素材库/
│
└── 项目文档/                          # 项目文档
    ├── 00_项目目标与约束.md
    ├── 01_实施方案.md
    └── 工作日志/
        └── 2026-05-15_V5.0启动.md
```

---

## 快速开始（源码开发）

### 环境要求

- **Python 3.12+**
- **Node.js 18+**（仅 Canvas UI 开发时需要）
- **Edge WebView2 Runtime**（Windows 11 自带，Win10 需手动安装）
- **Windows 10/11**（桌面端仅支持 Windows）

### 安装步骤

```bash
# 1. 进入源码目录
cd src/

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3.（可选）开发 Canvas UI 前端
cd canvas_module/canvas_ui/
npm install
```

### 运行

```bash
# 开发环境启动
cd src/
python native_client_app.py
```

或双击 `启动无限链接V5.0.bat`。

### Canvas UI 开发（热更新）

```bash
cd src/canvas_module/canvas_ui/
npm run dev     # 启动 Vite 开发服务器
```

修改前端代码后，运行 `npm run build` 将产物输出到 `src/modules/canvas_ui/app/`。

---

## 快速开始（直接使用）

> 如果您只需要使用软件而不进行开发，可以直接运行发布版。

1. 确保已安装 **Edge WebView2 Runtime**（[下载](https://go.microsoft.com/fwlink/p/?LinkId=2124703)）
2. 进入 `dist/` 目录
3. 运行 `启动.bat` 或直接双击 `无限链接 V5.0.exe`

首次使用需在设置中配置：
- **AI 服务密钥**：在设置中填入 apimart.ai 或 Coze API Token
- **AI 工作流 ID**：配置对应平台的 Bot ID（小红书/抖音等）

---

## 开发指南

### 技术栈

| 层级 | 技术 |
|------|------|
| 桌面外壳 | Python 3.12 + [pywebview](https://github.com/r0x0r/pywebview) + Edge WebView2 |
| Canvas 前端 | React 19 + TypeScript + [React Flow](https://reactflow.dev/) (@xyflow/react) |
| 状态管理 | Zustand |
| 样式 | TailwindCSS |
| 构建工具 | Vite |
| AI 引擎 | apimart.ai（OpenAI 兼容接口）/ Coze API |
| 打包 | PyInstaller 6.19 (--windowed) |

### 模块架构

```
┌─────────────────────────────────────────────────────────┐
│                 pywebview 桌面窗口                        │
│  ┌──────────────────────────────────────────────────┐   │
│  │               WebView2 渲染层                     │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │   │
│  │  │ 链接改写  │ │ GPT Image│ │   Canvas 画布    │  │   │
│  │  │ (V3.0)   │ │ (V4.0)   │ │   (V5.0 新增)    │  │   │
│  │  └──────────┘ └──────────┘ └──────────────────┘  │   │
│  └──────────────────────────────────────────────────┘   │
│                        │ JS Bridge                       │
│  ┌──────────────────────────────────────────────────┐   │
│  │            Python API 层                          │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │   │
│  │  │ Coze API │ │apimart.ai│ │ Canvas Server    │  │   │
│  │  │  调用    │ │  调用    │ │ (HTTP 服务)      │  │   │
│  │  └──────────┘ └──────────┘ └──────────────────┘  │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```
<img width="1372" height="877" alt="image" src="https://github.com/user-attachments/assets/89437bc3-90c1-4074-95e4-a2fa79d86d9a" />

### 模块隔离规则

| 模块 | 说明 | 约束 |
|------|------|------|
| V3.0 / V4.0 代码 | 链接改写、GPT Image、家纺 AI 摄影 | 保持只读，不做修改 |
| canvas_module (V5.0) | Canvas 裂变画布 | 独立目录，新增代码 |
| API Key | apimart.ai | 复用 GPT Image 模块配置，不新增配置项 |

### 构建打包

```bash
# 1. 构建 Canvas UI（如需更新前端）
cd src/canvas_module/canvas_ui/
npm run build

# 2. 更新 modules 目录
cp -r src/canvas_module/canvas_ui/dist/* src/modules/canvas_ui/app/

# 3. PyInstaller 打包
pyinstaller --windowed --onedir --name "无限链接 V5.0" ^
  --add-data "src/modules;modules" ^
  --add-data "src/ui;ui" ^
  --add-data "src/canvas_module;canvas_module" ^
  src/native_client_app.py
```

---

## 模块说明

### 1. 链接改写（V3.0）
- 输入小红书/抖音链接
- Coze Bot 自动提取原文
- 按选定平台风格 + 人设画像进行 AI 仿写
- 支持多平台：小红书图文、小红书口播、抖音口播、朋友圈、公众号
<img width="1086" height="840" alt="image" src="https://github.com/user-attachments/assets/e22515f3-866b-4c18-91dc-c8f284b82403" />

### 2. GPT Image（V4.0）
- 文生图 / 图生图 / 扩图 / 变体
- 基于 apimart.ai API
- 独立的配置面板和输出目录
<img width="1016" height="773" alt="image" src="https://github.com/user-attachments/assets/a38ba1e2-420b-4e4b-8c99-b13fba738876" />

### 3. 家纺 AI 摄影（V4.0）
- 家纺行业专用的 AI 摄影工作流
- 模特换装、场景搭设
- 文生图 + 图生图
<img width="981" height="794" alt="image" src="https://github.com/user-attachments/assets/10178b8a-59c0-41a8-b814-a8eea432c2a9" />

### 4. Canvas 裂变画布（V5.0）
- 见上方 [功能特性](#canvas-裂变画布v50-新增)

---

## 版本历史

| 版本 | 新增内容 | 体积 |
|------|----------|------|
| V3.0 | 基础链接改写 | ~800MB |
| V4.0 | GPT Image 生图 + 家纺 AI 摄影 | ~860MB |
| V5.0 | Canvas 裂变画布 | ~870MB |

---

## 许可证

本项目为本人持续开发项目，不得商用，下载后无法正常使用，仅做分享，非最终版。
