import { memo, useState } from 'react'
import { Handle, Position, NodeProps } from '@xyflow/react'
import { Maximize2 } from 'lucide-react'
import { CanvasNodeData } from '../types'
import useCanvasStore from '../store/canvasStore'
import Lightbox from '../components/Lightbox'

function ImageNode({ id, data }: NodeProps) {
  const nodeData = data as unknown as CanvasNodeData & { imageUrl?: string }
  const [imgError, setImgError] = useState(false)
  const [showLightbox, setShowLightbox] = useState(false)
  const setSelectedNode = useCanvasStore((s) => s.setSelectedNode)

  const isGenerating = nodeData.status === 'generating'
  const isError = nodeData.status === 'error'

  return (
    <>
      {showLightbox && nodeData.imageUrl && (
        <Lightbox
          src={String(nodeData.imageUrl)}
          alt={String(nodeData.label || '图片')}
          onClose={() => setShowLightbox(false)}
        />
      )}

      <div
        className={`
          relative rounded-xl overflow-hidden border-2 min-w-[180px] max-w-[280px]
          transition-all duration-200 cursor-pointer select-none shadow-sm
          ${isGenerating ? 'border-blue-400 animate-pulse' : ''}
          ${isError ? 'border-red-400' : 'border-gray-200'}
          hover:border-canvas-accent hover:shadow-lg hover:shadow-canvas-accent/10
        `}
        onClick={() => setSelectedNode(id)}
        style={{ background: '#fff' }}
      >
        <Handle type="target" position={Position.Top} className="!bg-canvas-accent !w-5 !h-5 !min-w-5 !min-h-5 !rounded-full" />
        <Handle type="source" position={Position.Bottom} className="!bg-canvas-accent !w-5 !h-5 !min-w-5 !min-h-5 !rounded-full" />

        {isGenerating && (
          <div className="absolute top-2 right-2 z-10 bg-blue-500 text-white text-xs px-2 py-0.5 rounded-full">
            {String(nodeData.progress || 0)}%
          </div>
        )}
        {isError && (
          <div className="absolute top-2 right-2 z-10 bg-red-500 text-white text-xs px-2 py-0.5 rounded-full">
            失败
          </div>
        )}

        {nodeData.imageUrl && !imgError ? (
          <div className="relative group">
            <img
              src={String(nodeData.imageUrl)}
              alt={String(nodeData.label || '图片')}
              className="w-full h-auto object-cover max-h-[200px]"
              onError={() => setImgError(true)}
              draggable={false}
            />
            <button
              onClick={(e) => {
                e.stopPropagation()
                setShowLightbox(true)
              }}
              className="absolute top-2 left-2 bg-black/40 hover:bg-black/60 text-white p-1 rounded-md opacity-0 group-hover:opacity-100 transition-opacity"
              title="查看大图"
            >
              <Maximize2 size={14} />
            </button>
          </div>
        ) : (
          <div className="w-full h-[120px] flex items-center justify-center bg-gray-100 text-gray-400 text-sm">
            {isGenerating ? '生成中...' : isError ? '生成失败' : '无图片'}
          </div>
        )}

        <div className="p-2 text-xs text-canvas-text-dim truncate border-t border-gray-100">
          {String(nodeData.label || '图片')}
        </div>
      </div>
    </>
  )
}

export default memo(ImageNode)
