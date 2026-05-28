import { create } from 'zustand'
import {
  Node,
  Edge,
  Connection,
  addEdge,
  applyNodeChanges,
  applyEdgeChanges,
  NodeChange,
  EdgeChange,
} from '@xyflow/react'
import { CanvasNodeData } from '../types'

const MAX_HISTORY = 50

interface HistorySnapshot {
  nodes: Node[]
  edges: Edge[]
}

interface CanvasState {
  nodes: Node[]
  edges: Edge[]
  nodeIdCounter: number
  selectedNodeId: string | null

  // History
  history: HistorySnapshot[]
  historyIndex: number

  setNodes: (nodes: Node[]) => void
  setEdges: (edges: Edge[]) => void
  onNodesChange: (changes: NodeChange[]) => void
  onEdgesChange: (changes: EdgeChange[]) => void
  onConnect: (connection: Connection) => void

  addNode: (type: string, position: { x: number; y: number }, data: Partial<CanvasNodeData>) => string
  updateNode: (id: string, data: Partial<CanvasNodeData>) => void
  deleteNode: (id: string) => void
  addEdgeBetween: (source: string, target: string) => void

  setSelectedNode: (id: string | null) => void
  getNode: (id: string) => Node | undefined

  // Undo/Redo
  undo: () => void
  redo: () => void
  canUndo: () => boolean
  canRedo: () => boolean

  // Prompt node generation trigger
  pendingPromptGenerate: { nodeId: string; prompt: string; refImages: string[] } | null
  setPendingPromptGenerate: (payload: { nodeId: string; prompt: string; refImages: string[] } | null) => void

  // Internal
  _pushHistory: () => void
}

const useCanvasStore = create<CanvasState>((set, get) => ({
  nodes: [],
  edges: [],
  nodeIdCounter: 0,
  selectedNodeId: null,
  pendingPromptGenerate: null,
  history: [],
  historyIndex: -1,

  _pushHistory: () => {
    const { nodes, edges, history, historyIndex } = get()
    const snapshot: HistorySnapshot = {
      nodes: JSON.parse(JSON.stringify(nodes)),
      edges: JSON.parse(JSON.stringify(edges)),
    }
    const newHistory = history.slice(0, historyIndex + 1)
    newHistory.push(snapshot)
    if (newHistory.length > MAX_HISTORY) {
      newHistory.shift()
    }
    set({ history: newHistory, historyIndex: newHistory.length - 1 })
  },

  undo: () => {
    const { history, historyIndex } = get()
    if (historyIndex <= 0) return
    const newIndex = historyIndex - 1
    const snapshot = history[newIndex]
    set({
      nodes: JSON.parse(JSON.stringify(snapshot.nodes)),
      edges: JSON.parse(JSON.stringify(snapshot.edges)),
      historyIndex: newIndex,
    })
  },

  redo: () => {
    const { history, historyIndex } = get()
    if (historyIndex >= history.length - 1) return
    const newIndex = historyIndex + 1
    const snapshot = history[newIndex]
    set({
      nodes: JSON.parse(JSON.stringify(snapshot.nodes)),
      edges: JSON.parse(JSON.stringify(snapshot.edges)),
      historyIndex: newIndex,
    })
  },

  canUndo: () => get().historyIndex > 0,
  canRedo: () => get().historyIndex < get().history.length - 1,

  setNodes: (nodes) => {
    set({ nodes })
  },

  setEdges: (edges) => {
    set({ edges })
  },

  onNodesChange: (changes) => {
    const hasStructural = changes.some((c) => c.type !== 'select' && c.type !== 'position')
    if (hasStructural) {
      get()._pushHistory()
    }
    set({ nodes: applyNodeChanges(changes, get().nodes) })
  },

  onEdgesChange: (changes) => {
    const hasStructural = changes.some((c) => c.type !== 'select')
    if (hasStructural) {
      get()._pushHistory()
    }
    set({ edges: applyEdgeChanges(changes, get().edges) })
  },

  onConnect: (connection) => {
    get()._pushHistory()
    set({ edges: addEdge(connection, get().edges) })
  },

  addNode: (type, position, data) => {
    get()._pushHistory()
    const id = `node_${get().nodeIdCounter}`
    set((s) => ({ nodeIdCounter: s.nodeIdCounter + 1 }))

    const newNode: Node = {
      id,
      type,
      position,
      data: {
        label: data.label || '',
        status: data.status || 'idle',
        ...data,
      },
    }
    set((s) => ({ nodes: [...s.nodes, newNode] }))
    return id
  },

  updateNode: (id, data) => {
    set((s) => ({
      nodes: s.nodes.map((n) =>
        n.id === id ? { ...n, data: { ...n.data, ...data } } : n
      ),
    }))
  },

  deleteNode: (id) => {
    get()._pushHistory()
    set((s) => ({
      nodes: s.nodes.filter((n) => n.id !== id),
      edges: s.edges.filter((e) => e.source !== id && e.target !== id),
      selectedNodeId: s.selectedNodeId === id ? null : s.selectedNodeId,
    }))
  },

  addEdgeBetween: (source, target) => {
    get()._pushHistory()
    const edgeId = `edge_${source}_${target}_${Date.now()}`
    set((s) => ({
      edges: [
        ...s.edges,
        {
          id: edgeId,
          source,
          target,
          type: 'branch',
          animated: true,
        },
      ],
    }))
  },

  setSelectedNode: (id) => set({ selectedNodeId: id }),
  getNode: (id) => get().nodes.find((n) => n.id === id),
  setPendingPromptGenerate: (payload) => set({ pendingPromptGenerate: payload }),
}))

export default useCanvasStore
