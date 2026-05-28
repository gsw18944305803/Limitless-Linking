import { memo, useState } from 'react'
import { Handle, Position, NodeProps } from '@xyflow/react'
import { Play, Film } from 'lucide-react'
import { CanvasNodeData } from '../types'
import useCanvasStore from '../store/canvasStore'

function VideoNode({ id, data }: NodeProps) {
  const nodeData = data as unknown as CanvasNodeData
  const [playing, setPlaying] = useState(false)
  const setSelectedNode = useCanvasStore((s) => s.setSelectedNode)

  return (
    <div
      className="relative rounded-xl overflow-hidden border-2 border-gray-200 min-w-[200px] max-w-[300px] hover:border-canvas-accent hover:shadow-lg hover:shadow-canvas-accent/10 transition-all duration-200 cursor-pointer select-none shadow-sm"
      onClick={() => setSelectedNode(id)}
      style={{ background: '#fff' }}
    >
      <Handle type="target" position={Position.Top} className="!bg-green-500 !w-5 !h-5 !min-w-5 !min-h-5 !rounded-full" />
      <Handle type="source" position={Position.Bottom} className="!bg-green-500 !w-5 !h-5 !min-w-5 !min-h-5 !rounded-full" />

      <div className="relative w-full h-[150px] bg-gray-100 flex items-center justify-center">
        {nodeData.videoUrl ? (
          playing ? (
            <video
              src={String(nodeData.videoUrl)}
              className="w-full h-full object-cover"
              controls
              autoPlay
              onEnded={() => setPlaying(false)}
            />
          ) : (
            <>
              <video src={String(nodeData.videoUrl)} className="w-full h-full object-cover opacity-50" />
              <button
                onClick={(e) => {
                  e.stopPropagation()
                  setPlaying(true)
                }}
                className="absolute inset-0 flex items-center justify-center bg-black/30 hover:bg-black/20 transition-colors"
              >
                <Play size={36} className="text-white" />
              </button>
            </>
          )
        ) : (
          <div className="flex flex-col items-center gap-2 text-gray-400">
            <Film size={32} />
            <span className="text-xs">视频</span>
          </div>
        )}
      </div>

      <div className="p-2 text-xs text-canvas-text-dim truncate border-t border-gray-100">
        {String(nodeData.label || '视频')}
      </div>
    </div>
  )
}

export default memo(VideoNode)
