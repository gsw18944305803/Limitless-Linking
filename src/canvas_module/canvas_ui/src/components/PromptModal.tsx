import { useState, useEffect, useRef } from 'react'
import { X, Sparkles } from 'lucide-react'

interface PromptModalProps {
  isOpen: boolean
  initialPrompt?: string
  title?: string
  refImages?: string[]
  onClose: () => void
  onSubmit: (prompt: string, count: number, size: string) => void
}

function RefImageThumb({ src }: { src: string }) {
  const [failed, setFailed] = useState(false)
  if (failed) return null
  return (
    <img
      src={src}
      alt="参考图"
      className="w-16 h-16 object-cover rounded-lg border border-gray-200"
      onError={() => setFailed(true)}
    />
  )
}

export default function PromptModal({
  isOpen,
  initialPrompt = '',
  title = 'AI 生图',
  refImages,
  onClose,
  onSubmit,
}: PromptModalProps) {
  const [prompt, setPrompt] = useState(initialPrompt)
  const [count, setCount] = useState(1)
  const [size, setSize] = useState('1024x1024')
  const inputRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    if (isOpen) {
      setPrompt(initialPrompt)
      setCount(1)
      setSize('1024x1024')
      setTimeout(() => inputRef.current?.focus(), 100)
    }
  }, [isOpen, initialPrompt])

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (!isOpen) return
      if (e.key === 'Escape') onClose()
      if (e.key === 'Enter' && e.ctrlKey) {
        onSubmit(prompt, count, size)
        onClose()
      }
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [isOpen, prompt, count, size, onClose, onSubmit])

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm">
      <div className="bg-white border border-gray-200 rounded-2xl w-[480px] max-w-[90vw] shadow-2xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
            <Sparkles size={18} className="text-canvas-accent" />
            {title}
          </h2>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {refImages && refImages.length > 0 && (
          <div className="mb-4">
            <label className="block text-xs text-gray-500 mb-2">
              参考图片 ({refImages.length} 张)
            </label>
            <div className="flex gap-2 flex-wrap">
              {refImages.map((src, i) => (
                <RefImageThumb key={i} src={src} />
              ))}
            </div>
          </div>
        )}

        <div className="mb-4">
          <label className="block text-xs text-gray-500 mb-2">提示词</label>
          <textarea
            ref={inputRef}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="描述你想生成的图片内容..."
            className="w-full h-[100px] bg-gray-50 border border-gray-200 rounded-xl p-3 text-sm text-gray-900 placeholder-gray-400 resize-none focus:outline-none focus:border-canvas-accent transition-colors"
          />
        </div>

        <div className="flex gap-4 mb-6">
          <div className="flex-1">
            <label className="block text-xs text-gray-500 mb-2">生成数量</label>
            <div className="flex gap-1">
              {[1, 2, 4].map((n) => (
                <button
                  key={n}
                  onClick={() => setCount(n)}
                  className={`
                    flex-1 py-1.5 text-sm rounded-lg transition-colors
                    ${count === n
                      ? 'bg-canvas-accent text-white'
                      : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                    }
                  `}
                >
                  {n}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="block text-xs text-gray-500 mb-2">尺寸</label>
            <select
              value={size}
              onChange={(e) => setSize(e.target.value)}
              className="bg-gray-100 border border-gray-200 rounded-lg px-3 py-1.5 text-sm text-gray-700 focus:outline-none focus:border-canvas-accent"
            >
              <option value="1024x1024">1:1 (1024)</option>
              <option value="1792x1024">16:9 (1792)</option>
              <option value="1024x1792">9:16 (1024)</option>
            </select>
          </div>
        </div>

        <div className="flex gap-3 justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm text-gray-500 hover:text-gray-700 transition-colors"
          >
            取消
          </button>
          <button
            onClick={() => {
              if (!prompt.trim()) return
              onSubmit(prompt, count, size)
              onClose()
            }}
            disabled={!prompt.trim()}
            className="px-6 py-2 text-sm bg-canvas-accent hover:bg-canvas-accent-dim disabled:bg-gray-200 disabled:text-gray-400 text-white rounded-xl transition-colors flex items-center gap-2"
          >
            <Sparkles size={14} />
            生成
            <kbd className="text-[10px] opacity-60 ml-2">Ctrl+Enter</kbd>
          </button>
        </div>
      </div>
    </div>
  )
}
