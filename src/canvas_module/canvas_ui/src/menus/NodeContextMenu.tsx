import { memo } from 'react'
import {
  Sparkles,
  Zap,
  Eraser,
  Maximize,
  Video,
  ImagePlus,
  Copy,
  Trash2,
  Grid3X3,
  LucideIcon,
} from 'lucide-react'

type MenuAction = {
  id: string
  label: string
  icon: LucideIcon
  danger?: boolean
  shortcut?: string
}

type MenuSeparator = {
  type: 'separator'
}

type MenuItem = MenuAction | MenuSeparator

interface NodeContextMenuProps {
  x: number
  y: number
  nodeType: string
  nodeId: string
  onClose: () => void
  onAction: (action: string) => void
}

const imageActions: MenuItem[] = [
  { id: 'fission', label: '裂变变体', icon: Sparkles, shortcut: 'T' },
  { id: 'txt2img', label: '以此为参考生图', icon: ImagePlus, shortcut: 'G' },
  { id: 'remove_bg', label: '去背景', icon: Eraser, shortcut: 'B' },
  { id: 'outpaint', label: '一键扩图', icon: Maximize, shortcut: 'O' },
  { id: 'img2video', label: '转视频', icon: Video, shortcut: 'V' },
  { type: 'separator' } as MenuSeparator,
  { id: 'save', label: '保存到本地', icon: Copy },
  { id: 'copy', label: '复制节点', icon: Copy },
  { type: 'separator' } as MenuSeparator,
  { id: 'delete', label: '删除', icon: Trash2, danger: true, shortcut: '⌫' },
]

const videoActions: MenuItem[] = [
  { id: 'storyboard', label: '生成十六宫格分镜', icon: Grid3X3, shortcut: 'S' },
  { id: 'capture_frame', label: '截取首帧', icon: ImagePlus, shortcut: 'F' },
  { id: 'copy', label: '复制节点', icon: Copy },
  { type: 'separator' } as MenuSeparator,
  { id: 'delete', label: '删除', icon: Trash2, danger: true, shortcut: '⌫' },
]

const promptActions: MenuItem[] = [
  { id: 'generate_from_prompt', label: '用此 Prompt 生图', icon: Zap, shortcut: 'G' },
  { id: 'copy', label: '复制节点', icon: Copy },
  { type: 'separator' } as MenuSeparator,
  { id: 'delete', label: '删除', icon: Trash2, danger: true, shortcut: '⌫' },
]

const noteActions: MenuItem[] = [
  { id: 'copy', label: '复制节点', icon: Copy },
  { type: 'separator' } as MenuSeparator,
  { id: 'delete', label: '删除', icon: Trash2, danger: true, shortcut: '⌫' },
]

function isSeparator(item: MenuItem): item is MenuSeparator {
  return 'type' in item && item.type === 'separator'
}

function NodeContextMenu({ x, y, nodeType, nodeId, onClose, onAction }: NodeContextMenuProps) {
  const actions: MenuItem[] =
    nodeType === 'image' ? imageActions :
    nodeType === 'video' ? videoActions :
    nodeType === 'prompt' ? promptActions :
    noteActions

  return (
    <>
      <div
        className="fixed inset-0 z-40"
        onClick={onClose}
        onContextMenu={(e) => { e.preventDefault(); onClose() }}
      />
      <div
        className="fixed z-50 bg-white border border-gray-200 rounded-xl py-1 min-w-[220px] shadow-xl"
        style={{ left: x, top: y }}
      >
        {actions.map((action, i) => {
          if (isSeparator(action)) {
            return <div key={`sep-${i}`} className="border-t border-gray-100 my-1" />
          }

          const Icon = action.icon
          return (
            <button
              key={action.id}
              className={`
                w-full flex items-center gap-3 px-3 py-2 text-sm text-left
                hover:bg-gray-50 transition-colors
                ${action.danger ? 'text-red-500 hover:!bg-red-50' : 'text-gray-700'}
              `}
              onClick={() => { onAction(action.id); onClose() }}
            >
              <Icon size={14} />
              <span className="flex-1">{action.label}</span>
              {action.shortcut && (
                <kbd className="text-[10px] text-gray-400 bg-gray-100 px-1.5 py-0.5 rounded">
                  {action.shortcut}
                </kbd>
              )}
            </button>
          )
        })}
      </div>
    </>
  )
}

export default memo(NodeContextMenu)
