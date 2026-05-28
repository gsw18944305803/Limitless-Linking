import { useEffect, useCallback } from 'react'
import { X, ZoomIn, ZoomOut, RotateCw } from 'lucide-react'
import { useState } from 'react'

interface LightboxProps {
  src: string
  alt?: string
  onClose: () => void
}

export default function Lightbox({ src, alt, onClose }: LightboxProps) {
  const [scale, setScale] = useState(1)
  const [rotation, setRotation] = useState(0)

  const handleKey = useCallback((e: KeyboardEvent) => {
    if (e.key === 'Escape') onClose()
    if (e.key === '+') setScale((s) => Math.min(s + 0.25, 4))
    if (e.key === '-') setScale((s) => Math.max(s - 0.25, 0.25))
    if (e.key === '0') setScale(1)
    if (e.key === 'r') setRotation((r) => (r + 90) % 360)
  }, [onClose])

  useEffect(() => {
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [handleKey])

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/80 backdrop-blur-sm"
      onClick={(e) => { if (e.target === e.currentTarget) onClose() }}
    >
      <button
        onClick={onClose}
        className="absolute top-4 right-4 text-white/70 hover:text-white p-2 rounded-full hover:bg-white/10 transition-colors"
      >
        <X size={28} />
      </button>

      <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex gap-2 bg-black/50 rounded-full px-4 py-2">
        <button onClick={() => setScale((s) => Math.max(s - 0.25, 0.25))} className="text-white/70 hover:text-white p-1" title="缩小 (-)">
          <ZoomOut size={20} />
        </button>
        <button onClick={() => setScale(1)} className="text-white/70 hover:text-white p-1 text-xs font-mono px-2" title="重置">
          {Math.round(scale * 100)}%
        </button>
        <button onClick={() => setScale((s) => Math.min(s + 0.25, 4))} className="text-white/70 hover:text-white p-1" title="放大 (+)">
          <ZoomIn size={20} />
        </button>
        <button onClick={() => setRotation((r) => (r + 90) % 360)} className="text-white/70 hover:text-white p-1" title="旋转 (R)">
          <RotateCw size={20} />
        </button>
      </div>

      <img
        src={src}
        alt={alt || '预览'}
        className="max-w-[90vw] max-h-[90vh] object-contain rounded-lg transition-transform duration-200"
        style={{ transform: `scale(${scale}) rotate(${rotation}deg)` }}
        onClick={(e) => e.stopPropagation()}
        draggable={false}
      />
    </div>
  )
}
