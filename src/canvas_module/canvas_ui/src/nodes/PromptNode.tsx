import { memo, useState, useMemo } from 'react'
import { Handle, Position, NodeProps } from '@xyflow/react'
import { Edit3, Play, Sparkles, Image, X } from 'lucide-react'
import { CanvasNodeData } from '../types'
import useCanvasStore from '../store/canvasStore'

function RefThumb({ src, onRemove }: { src: string; onRemove?: () => void }) {
  const [failed, setFailed] = useState(false)
  if (failed) return null
  return (
    <div className="relative group">
      <img
        src={src}
        alt="参考图"
        className="w-10 h-10 object-cover rounded-lg border border-yellow-300"
        onError={() => setFailed(true)}
      />
      {onRemove && (
        <button
          onClick={(e) => { e.stopPropagation(); onRemove() }}
          className="absolute -top-1.5 -right-1.5 bg-red-400 text-white rounded-full p-0.5 opacity-0 group-hover:opacity-100 transition-opacity"
        >
          <X size={10} />
        </button>
      )}
    </div>
  )
}

function PromptNode({ id, data }: NodeProps) {
  const nodeData = data as unknown as CanvasNodeData
  const [editing, setEditing] = useState(false)
  const [text, setText] = useState(String(nodeData.promptText || ''))

  const updateNode = useCanvasStore((s) => s.updateNode)
  const setSelectedNode = useCanvasStore((s) => s.setSelectedNode)
  const setPendingPromptGenerate = useCanvasStore((s) => s.setPendingPromptGenerate)

  // Read connected image nodes from edges
  const edges = useCanvasStore((s) => s.edges)
  const nodes = useCanvasStore((s) => s.nodes)

  const connectedImages = useMemo(() => {
    return edges
      .filter((e) => e.target === id)
      .map((e) => nodes.find((n) => n.id === e.source))
      .filter((n): n is typeof n => !!n && n.type === 'image')
      .map((n) => {
        const d = n.data as Record<string, unknown> | undefined
        return { id: n.id, imageUrl: d?.imageUrl ? String(d.imageUrl) : '', label: String(d?.label || '') }
      })
      .filter((img) => img.imageUrl)
  }, [edges, nodes, id])

  const hasRefImages = connectedImages.length > 0

  const handleSave = () => {
    updateNode(id, { promptText: text, label: text.slice(0, 30) + (text.length > 30 ? '...' : '') })
    setEditing(false)
  }

  const handleGenerate = () => {
    const promptText = String(nodeData.promptText || text || '')
    if (!promptText.trim()) {
      setEditing(true)
      return
    }
    setPendingPromptGenerate({
      nodeId: id,
      prompt: promptText,
      refImages: connectedImages.map((img) => img.imageUrl),
    })
  }

  return (
    <div
      className="relative rounded-xl border-2 min-w-[220px] max-w-[340px] transition-all duration-200 cursor-pointer select-none shadow-sm"
      onClick={() => setSelectedNode(id)}
      style={{
        background: hasRefImages ? '#fef3c7' : '#fefce8',
        borderColor: hasRefImages ? '#f59e0b' : '#fcd34d',
      }}
    >
      {/* Input — receive connections from image nodes */}
      <Handle
        type="target"
        position={Position.Top}
        className="!bg-yellow-500 !w-5 !h-5 !min-w-5 !min-h-5 !rounded-full"
      />

      <div className="p-3">
        {/* Header */}
        <div className="flex items-center gap-2 mb-2">
          <Edit3 size={14} className="text-yellow-600" />
          <span className="text-xs text-yellow-600 font-medium">Prompt</span>
          {hasRefImages && (
            <span className="text-[10px] bg-yellow-400/30 text-yellow-700 px-1.5 py-0.5 rounded-full font-medium">
              {connectedImages.length} 参考
            </span>
          )}
        </div>

        {/* Reference image thumbnails */}
        {hasRefImages && (
          <div className="mb-2">
            <div className="flex gap-1.5 flex-wrap">
              {connectedImages.map((img) => (
                <RefThumb key={img.id} src={img.imageUrl} />
              ))}
            </div>
          </div>
        )}

        {/* Prompt editing / display */}
        {editing ? (
          <div className="space-y-2">
            <textarea
              className="w-full h-[80px] bg-white/60 border border-yellow-300 rounded-lg p-2 text-sm text-yellow-900 resize-none focus:outline-none focus:border-yellow-400 placeholder-yellow-300"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="描述你想生成的图片..."
              autoFocus
              onKeyDown={(e) => {
                if (e.key === 'Enter' && e.ctrlKey) handleSave()
                if (e.key === 'Escape') {
                  setText(String(nodeData.promptText || ''))
                  setEditing(false)
                }
              }}
            />
            <div className="flex gap-2 justify-end">
              <button
                className="text-xs px-2 py-1 rounded bg-gray-200 text-gray-600 hover:bg-gray-300"
                onClick={(e) => {
                  e.stopPropagation()
                  setText(String(nodeData.promptText || ''))
                  setEditing(false)
                }}
              >
                取消
              </button>
              <button
                className="text-xs px-2 py-1 rounded bg-yellow-500 text-white hover:bg-yellow-600 flex items-center gap-1"
                onClick={(e) => {
                  e.stopPropagation()
                  handleSave()
                }}
              >
                <Play size={10} />
                保存
              </button>
            </div>
          </div>
        ) : (
          <div
            className="text-sm text-yellow-800 leading-relaxed cursor-text min-h-[20px] mb-2"
            onDoubleClick={(e) => {
              e.stopPropagation()
              setEditing(true)
            }}
          >
            {String(nodeData.promptText || '') || (
              <span className="text-gray-400 italic">
                {hasRefImages ? '输入提示词描述变化...' : '双击编辑提示词...'}
              </span>
            )}
          </div>
        )}

        {/* Generate button */}
        {!editing && (
          <button
            onClick={(e) => {
              e.stopPropagation()
              handleGenerate()
            }}
            className="w-full flex items-center justify-center gap-2 py-1.5 text-xs bg-yellow-500 hover:bg-yellow-600 disabled:bg-yellow-200 disabled:text-yellow-400 text-white rounded-lg transition-colors font-medium"
            disabled={!nodeData.promptText && !text}
          >
            <Sparkles size={12} />
            生成
            <kbd className="text-[9px] opacity-60 ml-1">Ctrl+Enter</kbd>
          </button>
        )}
      </div>

      {/* Output — source connections to generated images */}
      <Handle
        type="source"
        position={Position.Bottom}
        className="!bg-yellow-500 !w-5 !h-5 !min-w-5 !min-h-5 !rounded-full"
      />
    </div>
  )
}

export default memo(PromptNode)
