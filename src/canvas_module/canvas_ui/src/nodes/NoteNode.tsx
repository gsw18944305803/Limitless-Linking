import { memo, useState } from 'react'
import { Handle, Position, NodeProps } from '@xyflow/react'
import { StickyNote } from 'lucide-react'
import { CanvasNodeData } from '../types'
import useCanvasStore from '../store/canvasStore'

function NoteNode({ id, data }: NodeProps) {
  const nodeData = data as unknown as CanvasNodeData
  const [editing, setEditing] = useState(false)
  const [text, setText] = useState(String(nodeData.noteText || ''))
  const updateNode = useCanvasStore((s) => s.updateNode)
  const setSelectedNode = useCanvasStore((s) => s.setSelectedNode)

  const handleSave = () => {
    updateNode(id, { noteText: text, label: '📝 ' + (text.slice(0, 20) || '便签') })
    setEditing(false)
  }

  return (
    <div
      className="relative rounded-xl border-2 border-green-200 min-w-[180px] max-w-[260px] hover:border-green-300 transition-all duration-200 cursor-pointer select-none shadow-sm"
      onClick={() => setSelectedNode(id)}
      style={{ background: '#f0fdf4' }}
    >
      <Handle type="target" position={Position.Top} className="!bg-green-500 !w-5 !h-5 !min-w-5 !min-h-5 !rounded-full" />

      <div className="p-3">
        <div className="flex items-center gap-2 mb-2">
          <StickyNote size={14} className="text-green-600" />
          <span className="text-xs text-green-600 font-medium">便签</span>
        </div>

        {editing ? (
          <div className="space-y-2">
            <textarea
              className="w-full h-[70px] bg-white/60 border border-green-300 rounded-lg p-2 text-sm text-green-900 resize-none focus:outline-none focus:border-green-400 placeholder-green-300"
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="写点什么..."
              autoFocus
              onKeyDown={(e) => {
                if (e.key === 'Escape') {
                  setText(String(nodeData.noteText || ''))
                  setEditing(false)
                }
              }}
              onBlur={handleSave}
            />
          </div>
        ) : (
          <div
            className="text-sm text-green-800 leading-relaxed cursor-text min-h-[20px]"
            onDoubleClick={(e) => {
              e.stopPropagation()
              setEditing(true)
            }}
          >
            {String(nodeData.noteText || '') || <span className="text-gray-400 italic">双击编辑...</span>}
          </div>
        )}
      </div>
    </div>
  )
}

export default memo(NoteNode)
