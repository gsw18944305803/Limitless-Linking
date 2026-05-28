import { Image, Sparkles } from 'lucide-react'

interface SelectionToolbarProps {
  imageCount: number
  onGenerate: () => void
}

export default function SelectionToolbar({ imageCount, onGenerate }: SelectionToolbarProps) {
  if (imageCount < 1) return null

  return (
    <div className="absolute bottom-6 left-1/2 -translate-x-1/2 z-40 flex items-center gap-3 bg-white border border-gray-200 rounded-2xl shadow-xl px-4 py-3 animate-in slide-in-from-bottom-2">
      <div className="flex items-center gap-2 text-sm text-gray-600">
        <Image size={16} className="text-canvas-accent" />
        <span>已选 <strong className="text-canvas-accent">{imageCount}</strong> 张图片</span>
      </div>
      <button
        onClick={onGenerate}
        className="flex items-center gap-2 px-4 py-1.5 bg-canvas-accent hover:bg-canvas-accent-dim text-white text-sm font-medium rounded-xl transition-colors"
      >
        <Sparkles size={14} />
        参考生图
      </button>
    </div>
  )
}
