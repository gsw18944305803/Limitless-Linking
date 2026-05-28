import { useState, useEffect, useCallback } from 'react'
import { FolderOpen, Trash2, X } from 'lucide-react'
import api from '../api/canvasApi'

interface Props {
  onLoad: (projectId: string) => void
  onClose: () => void
}

interface Project {
  id: string
  name: string
  created_at: string
  updated_at: string
  node_count: number
  edge_count: number
}

export default function LoadProjectModal({ onLoad, onClose }: Props) {
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)

  const fetchProjects = useCallback(async () => {
    setLoading(true)
    const res = await api.listProjects()
    if (res?.ok) setProjects(res.projects as Project[])
    setLoading(false)
  }, [])

  useEffect(() => { fetchProjects() }, [fetchProjects])

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`确定删除「${name}」？此操作不可撤销。`)) return
    await api.deleteProject(id)
    setProjects((prev) => prev.filter((p) => p.id !== id))
  }

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/40 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-2xl shadow-2xl p-6 w-[440px] max-w-[90vw] max-h-[80vh] flex flex-col space-y-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between flex-shrink-0">
          <h3 className="text-base font-bold text-gray-800 flex items-center gap-2">
            <FolderOpen size={18} className="text-blue-600" />
            加载画布项目
          </h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 transition-colors">
            <X size={18} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto min-h-0 space-y-2">
          {loading ? (
            <div className="text-center py-8 text-sm text-gray-400">加载中...</div>
          ) : projects.length === 0 ? (
            <div className="text-center py-8 text-sm text-gray-400">
              还没有保存的项目。在画布中点击「保存」来创建第一个项目。
            </div>
          ) : (
            projects.map((p) => (
              <div
                key={p.id}
                className="flex items-center gap-3 p-3 rounded-xl border border-gray-100 hover:border-blue-200 hover:bg-blue-50/50 transition-all cursor-pointer group"
                onClick={() => onLoad(p.id)}
              >
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium text-gray-800 truncate">{p.name}</div>
                  <div className="text-[10px] text-gray-400 mt-0.5">
                    {p.node_count} 节点 · {p.edge_count} 连线 · {p.updated_at || p.created_at}
                  </div>
                </div>
                <button
                  onClick={(e) => {
                    e.stopPropagation()
                    handleDelete(p.id, p.name)
                  }}
                  className="text-gray-300 hover:text-red-500 transition-colors opacity-0 group-hover:opacity-100 p-1"
                  title="删除"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="flex-shrink-0 pt-1">
          <button
            onClick={onClose}
            className="w-full py-2 text-sm text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
          >
            取消
          </button>
        </div>
      </div>
    </div>
  )
}
