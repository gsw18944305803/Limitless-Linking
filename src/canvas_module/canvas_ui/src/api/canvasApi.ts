import { GenerationParams, GenerationResult } from '../types'

declare global {
  interface Window {
    pywebview?: {
      api: Record<string, (...args: unknown[]) => unknown>
    }
  }
}

type ApiResult = Record<string, unknown>

let _reqId = 0

function isInIframe(): boolean {
  try { return window.self !== window.top }
  catch { return false }
}

function isNative(): boolean {
  return typeof window !== 'undefined' && !!window.pywebview?.api
}

// Bridge to parent window (shell UI) via postMessage. Used when running in iframe.
function callParent(method: string, args: unknown[]): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const id = `capi_${++_reqId}_${Date.now()}`
    const handler = (e: MessageEvent) => {
      if (e.data?.source === 'canvas-shell' && e.data?.id === id) {
        window.removeEventListener('message', handler)
        if (e.data.error) {
          console.error(`[canvasApi] ${method} error:`, e.data.error)
          reject(new Error(e.data.error))
        } else {
          resolve(e.data.result)
        }
      }
    }
    window.addEventListener('message', handler)
    window.parent.postMessage({ source: 'canvas-iframe', id, method, args }, '*')
    setTimeout(() => {
      window.removeEventListener('message', handler)
      console.error(`[canvasApi] ${method} timeout after 120s`)
      reject(new Error('postMessage timeout'))
    }, 120000)
  })
}

async function call(method: string, args: unknown[]): Promise<ApiResult | null> {
  return new Promise(async (resolve) => {
    try {
      if (isNative()) {
        const fn = window.pywebview!.api[method]
        if (typeof fn === 'function') {
          const result = await fn(...args)
          resolve(result as ApiResult)
          return
        }
      }
      if (isInIframe()) {
        const result = await callParent(method, args)
        resolve(result as ApiResult)
        return
      }
      // Running standalone — no pywebview and not in iframe
      console.warn(`[canvasApi] ${method}: not in pywebview or iframe, resolving null`)
      resolve(null)
    } catch (err) {
      console.error(`[canvasApi] ${method} exception:`, err)
      resolve(null)
    }
  })
}

const api = {
  async getTemplates() {
    try {
      const result = await call('canvas_get_templates', [])
      if (result) return result
    } catch { /* fall through to mock */ }
    return {
      ok: true,
      templates: {
        txt2img: { name: '文生图', description: '输入文字生成图片', api: 'images.generations', params: ['prompt', 'size', 'n'], defaults: { size: '1024x1024', n: 1 } },
        img2img: { name: '裂变变体', description: '基于图片生成变体', api: 'images.edits', params: ['image', 'prompt', 'n'], defaults: { n: 4 } },
        remove_bg: { name: '去背景', description: '移除图片背景', api: 'images.edits', params: ['image'], defaults: {} },
        outpaint: { name: '一键扩图', description: '扩展图片', api: 'images.edits', params: ['image', 'direction'], defaults: { direction: 'all' } },
        img2video: { name: '图转视频', description: '图片转视频', api: 'seedance.video', params: ['image', 'duration', 'style'], defaults: { duration: '4s', style: 'smooth' } },
      },
    }
  },

  async generate(params: GenerationParams): Promise<GenerationResult> {
    try {
      const result = await call('canvas_generate', [params.template, params])
      if (result) return result as unknown as GenerationResult
    } catch { /* fall through to mock */ }
    console.log('[Mock] generate:', params)
    return {
      ok: true,
      images: [`https://picsum.photos/seed/${Date.now()}/1024/1024`],
      task_id: `mock_${Date.now()}`,
    }
  },

  async fission(image: string, prompt: string, count: number): Promise<GenerationResult> {
    try {
      const result = await call('canvas_fission', [image, prompt, count])
      if (result) return result as unknown as GenerationResult
    } catch { /* fall through to mock */ }
    console.log('[Mock] fission:', count)
    const images = Array.from({ length: count }, (_, i) =>
      `https://picsum.photos/seed/${Date.now()}_${i}/1024/1024`
    )
    return { ok: true, images, count, successful: count }
  },

  async getProgress(taskId: string) {
    try {
      const result = await call('canvas_get_progress', [taskId])
      if (result) return result
    } catch { /* fall through */ }
    return { ok: true, task: { stage: 'done', progress: 100, message: 'Mock' } }
  },

  async uploadFile(filePath: string) {
    try {
      const result = await call('canvas_upload_file', [filePath])
      if (result) return result
    } catch { /* fall through */ }
    return { ok: false, error: '非原生环境不支持上传' }
  },

  async pickImage(multiple = false): Promise<string[]> {
    try {
      const result = await call('pick_image', [multiple])
      if (result) {
        if (!result) return []
        return Array.isArray(result) ? result as unknown as string[] : [result as unknown as string]
      }
    } catch { /* fall through */ }
    return []
  },

  async storyboard(filePath: string) {
    try {
      const result = await call('canvas_storyboard', [filePath])
      if (result) return result
    } catch { /* fall through */ }
    return { ok: false, error: '非原生环境不支持分镜' }
  },

  async saveImage(dataUrl: string, suggestedName: string) {
    try {
      const result = await call('canvas_save_image', [dataUrl, suggestedName])
      if (result) return result
    } catch { /* fall through */ }
    console.log('[Mock] save:', suggestedName)
    return { ok: false, error: '非原生环境不支持保存' }
  },

  async saveState(stateJson: string) {
    try {
      const result = await call('canvas_save_state', [stateJson])
      if (result) return result
    } catch { /* fall through */ }
    localStorage.setItem('canvas_state', stateJson)
    return { ok: true }
  },

  async loadState() {
    try {
      const result = await call('canvas_load_state', [])
      if (result) return result
    } catch { /* fall through */ }
    const saved = localStorage.getItem('canvas_state')
    if (saved) {
      try { return { ok: true, data: JSON.parse(saved) } }
      catch { return { ok: true, data: null } }
    }
    return { ok: true, data: null }
  },

  // ---- 项目保存/加载 ----
  async saveProject(name: string, stateJson: string, projectId?: string) {
    try {
      const result = await call('canvas_save_project', [name, stateJson, projectId || ''])
      if (result) return result as { ok: boolean; project_id?: string; error?: string }
    } catch { /* fall through */ }
    // 降级：保存到 localStorage
    const pid = projectId || `proj-${Date.now()}`
    const projects = JSON.parse(localStorage.getItem('canvas_projects') || '{}')
    projects[pid] = { id: pid, name, state: JSON.parse(stateJson), updated_at: new Date().toISOString() }
    localStorage.setItem('canvas_projects', JSON.stringify(projects))
    return { ok: true, project_id: pid }
  },

  async listProjects() {
    try {
      const result = await call('canvas_list_projects', [])
      if (result) return result as { ok: boolean; projects: Array<{ id: string; name: string; created_at: string; updated_at: string; node_count: number; edge_count: number }> }
    } catch { /* fall through */ }
    // 降级：从 localStorage 读取
    const projects = JSON.parse(localStorage.getItem('canvas_projects') || '{}')
    return { ok: true, projects: Object.values(projects) as any[] }
  },

  async loadProject(projectId: string) {
    try {
      const result = await call('canvas_load_project', [projectId])
      if (result) return result as { ok: boolean; data?: any; name?: string; error?: string }
    } catch { /* fall through */ }
    // 降级：从 localStorage 读取
    const projects = JSON.parse(localStorage.getItem('canvas_projects') || '{}')
    const proj = projects[projectId]
    if (proj) return { ok: true, data: proj.state, name: proj.name }
    return { ok: false, error: '项目不存在' }
  },

  async deleteProject(projectId: string) {
    try {
      const result = await call('canvas_delete_project', [projectId])
      if (result) return result as { ok: boolean; error?: string }
    } catch { /* fall through */ }
    const projects = JSON.parse(localStorage.getItem('canvas_projects') || '{}')
    delete projects[projectId]
    localStorage.setItem('canvas_projects', JSON.stringify(projects))
    return { ok: true }
  },
}

export default api
