import { Node, Edge } from '@xyflow/react'

export type CanvasNodeType = 'image' | 'video' | 'prompt' | 'note'

export interface CanvasNodeData {
  [key: string]: unknown
  label: string
  imageUrl?: string
  videoUrl?: string
  promptText?: string
  noteText?: string
  parentNodeId?: string
  status: 'idle' | 'generating' | 'done' | 'error'
  progress?: number
  progressMessage?: string
  template?: string
  seed?: number
}

export type CanvasNode = Node<CanvasNodeData, CanvasNodeType>
export type CanvasEdge = Edge

export interface GenerationParams {
  template: string
  prompt?: string
  image?: string | string[]
  n?: number
  size?: string
  quality?: string
}

export interface GenerationResult {
  ok: boolean
  images?: string[]
  task_id?: string
  error?: string
  count?: number
  successful?: number
}

export interface Template {
  name: string
  description: string
  api: string
  params: string[]
  defaults: Record<string, unknown>
}

export interface TemplateMap {
  [key: string]: Template
}
