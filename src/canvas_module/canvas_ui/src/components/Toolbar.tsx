import { memo } from 'react'
import {
  ImagePlus,
  Plus,
  StickyNote,
  Upload,
  ZoomIn,
  ZoomOut,
  Maximize,
  Trash2,
  Save,
  FolderOpen,
} from 'lucide-react'

interface ToolbarProps {
  onAddPrompt: () => void
  onAddNote: () => void
  onUploadImage: () => void
  onUploadVideo: () => void
  onZoomIn: () => void
  onZoomOut: () => void
  onFitView: () => void
  onClearCanvas: () => void
  onSaveProject?: () => void
  onLoadProject?: () => void
  projectName?: string
}

function Toolbar({
  onAddPrompt,
  onAddNote,
  onUploadImage,
  onUploadVideo,
  onZoomIn,
  onZoomOut,
  onFitView,
  onClearCanvas,
  onSaveProject,
  onLoadProject,
  projectName,
}: ToolbarProps) {
  return (
    <div className="absolute top-4 left-1/2 -translate-x-1/2 z-30 flex items-center gap-1 bg-white/95 backdrop-blur-sm border border-gray-200 rounded-xl px-2 py-1.5 shadow-lg">
      {/* Save / Load */}
      {onSaveProject && (
        <ToolbarButton title="保存项目" onClick={onSaveProject}>
          <Save size={15} className="text-blue-500" />
        </ToolbarButton>
      )}
      {onLoadProject && (
        <ToolbarButton title="加载项目" onClick={onLoadProject}>
          <FolderOpen size={15} className="text-blue-500" />
        </ToolbarButton>
      )}
      {(onSaveProject || onLoadProject) && (
        <>
          {projectName && (
            <span className="text-[10px] text-gray-400 max-w-[120px] truncate px-1 font-medium">{projectName}</span>
          )}
          <div className="w-px h-5 bg-gray-200 mx-1" />
        </>
      )}

      <ToolbarButton title="添加 Prompt (P)" onClick={onAddPrompt}>
        <Plus size={15} className="text-yellow-500" />
      </ToolbarButton>
      <ToolbarButton title="添加便签 (N)" onClick={onAddNote}>
        <StickyNote size={15} className="text-green-500" />
      </ToolbarButton>

      <div className="w-px h-5 bg-gray-200 mx-1" />

      <ToolbarButton title="上传图片" onClick={onUploadImage}>
        <ImagePlus size={15} className="text-blue-500" />
      </ToolbarButton>
      <ToolbarButton title="上传视频" onClick={onUploadVideo}>
        <Upload size={15} className="text-purple-500" />
      </ToolbarButton>

      <div className="w-px h-5 bg-gray-200 mx-1" />

      <ToolbarButton title="放大" onClick={onZoomIn}>
        <ZoomIn size={15} />
      </ToolbarButton>
      <ToolbarButton title="缩小" onClick={onZoomOut}>
        <ZoomOut size={15} />
      </ToolbarButton>
      <ToolbarButton title="适应画布" onClick={onFitView}>
        <Maximize size={15} />
      </ToolbarButton>

      <div className="w-px h-5 bg-gray-200 mx-1" />

      <button
        title="一键清空画布"
        onClick={onClearCanvas}
        className="flex items-center gap-1 px-2 py-1 rounded-lg text-red-500 hover:bg-red-50 transition-colors text-xs font-medium"
      >
        <Trash2 size={14} />
        <span>一键清空</span>
      </button>
    </div>
  )
}

function ToolbarButton({
  title,
  onClick,
  children,
}: {
  title: string
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      title={title}
      onClick={onClick}
      className="p-1.5 rounded-lg text-gray-400 hover:text-gray-700 hover:bg-gray-100 transition-colors"
    >
      {children}
    </button>
  )
}

export default memo(Toolbar)
