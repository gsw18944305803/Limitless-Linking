import { useCallback, useState, useRef, useEffect } from 'react'
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useReactFlow,
  useOnSelectionChange,
  type Node,
  type Edge,
} from '@xyflow/react'
import '@xyflow/react/dist/style.css'

import useCanvasStore from './store/canvasStore'
import api from './api/canvasApi'

import ImageNode from './nodes/ImageNode'
import VideoNode from './nodes/VideoNode'
import PromptNode from './nodes/PromptNode'
import NoteNode from './nodes/NoteNode'
import BranchEdge from './edges/BranchEdge'
import NodeContextMenu from './menus/NodeContextMenu'
import PromptModal from './components/PromptModal'
import Toolbar from './components/Toolbar'
import SelectionToolbar from './components/SelectionToolbar'
import SaveProjectModal from './components/SaveProjectModal'
import LoadProjectModal from './components/LoadProjectModal'

const nodeTypes = {
  image: ImageNode,
  video: VideoNode,
  prompt: PromptNode,
  note: NoteNode,
}

const edgeTypes = {
  branch: BranchEdge,
}

export default function Canvas() {
  const {
    nodes, edges,
    onNodesChange, onEdgesChange, onConnect,
    addNode, updateNode, deleteNode, addEdgeBetween,
    setSelectedNode, selectedNodeId, getNode,
  } = useCanvasStore()

  const { zoomIn, zoomOut, fitView } = useReactFlow()
  const [promptModal, setPromptModal] = useState<{
    open: boolean
    initialPrompt?: string
    title?: string
    sourceNodeId?: string
    refImages?: string[]
    sourceNodeIds?: string[]
  }>({ open: false })

  // Multi-selection tracking
  const [selectedNodeIds, setSelectedNodeIds] = useState<string[]>([])
  useOnSelectionChange({
    onChange: ({ nodes: selNodes }) => {
      setSelectedNodeIds(selNodes.map((n) => n.id))
    },
  })

  // Compute selected image nodes for the floating toolbar
  const selectedImageNodes = selectedNodeIds
    .map((nid) => getNode(nid))
    .filter((n): n is Node => !!n && n.type === 'image')

  const handleSelectionGenerate = useCallback(() => {
    const refImages: string[] = []
    for (const n of selectedImageNodes) {
      const d = n.data as Record<string, unknown> | undefined
      if (d?.imageUrl) refImages.push(String(d.imageUrl))
    }
    if (refImages.length === 0) return
    setPromptModal({
      open: true,
      title: `参考生图（${refImages.length} 张参考图）`,
      initialPrompt: '',
      refImages,
      sourceNodeIds: selectedImageNodes.map((n) => n.id),
    })
  }, [selectedImageNodes])

  // Context menu state
  const [ctxMenu, setCtxMenu] = useState<{
    x: number; y: number
    nodeType: string; nodeId: string
  } | null>(null)

  // Drag-drop state
  const [dragOver, setDragOver] = useState(false)
  const dragCounterRef = useRef(0)

  // Save/Load modals
  const [showSaveModal, setShowSaveModal] = useState(false)
  const [showLoadModal, setShowLoadModal] = useState(false)
  const [projectName, setProjectName] = useState('')
  const [projectId, setProjectId] = useState('')

  // Canvas persistence — load on mount
  useEffect(() => {
    api.loadState().then((result) => {
      if (result.ok && result.data) {
        const data = result.data as { nodes?: Node[]; edges?: Edge[]; nodeIdCounter?: number; _projectName?: string; _projectId?: string }
        if (data.nodes?.length) {
          useCanvasStore.getState().setNodes(data.nodes)
        }
        if (data.edges?.length) {
          useCanvasStore.getState().setEdges(data.edges)
        }
        if (typeof data.nodeIdCounter === 'number') {
          useCanvasStore.setState({ nodeIdCounter: data.nodeIdCounter })
        }
        if (data._projectName) setProjectName(data._projectName)
        if (data._projectId) setProjectId(data._projectId)
      }
    })
  }, [])

  // Canvas persistence — auto-save on change (debounced)
  const saveTimerRef = useRef<ReturnType<typeof setTimeout>>(undefined)
  useEffect(() => {
    if (nodes.length === 0 && edges.length === 0) return
    clearTimeout(saveTimerRef.current)
    saveTimerRef.current = setTimeout(() => {
      const state = {
        nodes,
        edges,
        nodeIdCounter: useCanvasStore.getState().nodeIdCounter,
        _projectName: projectName,
        _projectId: projectId,
      }
      api.saveState(JSON.stringify(state))
    }, 500)
  }, [nodes, edges, projectName, projectId])

  // Save on close — auto-save + remind if unnamed
  useEffect(() => {
    const save = () => {
      const state = {
        nodes: useCanvasStore.getState().nodes,
        edges: useCanvasStore.getState().edges,
        nodeIdCounter: useCanvasStore.getState().nodeIdCounter,
        _projectName: projectName,
        _projectId: projectId,
      }
      api.saveState(JSON.stringify(state))
    }
    const beforeUnload = (e: BeforeUnloadEvent) => {
      const s = useCanvasStore.getState()
      if (s.nodes.length > 0 && !projectName) {
        e.preventDefault()
        e.returnValue = '你有未命名的画布项目，确定离开吗？建议先保存。'
      }
      save()
    }
    window.addEventListener('beforeunload', beforeUnload)
    return () => window.removeEventListener('beforeunload', beforeUnload)
  }, [projectName, projectId])

  // Watch for PromptNode generation trigger
  const handlePromptNodeGenerate = useCallback(async (nodeId: string, prompt: string, refImages: string[]) => {
    const promptNode = getNode(nodeId)
    const baseX = promptNode ? promptNode.position.x : window.innerWidth / 2 - 140
    const baseY = promptNode ? promptNode.position.y + 180 : window.innerHeight / 2

    const refPayload = refImages.length === 1 ? refImages[0] : (refImages.length > 1 ? refImages : undefined)

    for (let i = 0; i < 1; i++) {
      const imgNodeId = addNode('image', {
        x: baseX + (i - 0) * 320,
        y: baseY + 40,
      }, {
        label: '生成中...',
        status: 'generating',
        progress: 0,
      })

      addEdgeBetween(nodeId, imgNodeId)

      const result = await api.generate({
        template: 'txt2img',
        prompt,
        n: 1,
        size: '1024x1024',
        image: refPayload,
      })

      if (result.ok && result.images?.[0]) {
        updateNode(imgNodeId, {
          imageUrl: result.images[0],
          label: prompt.slice(0, 25),
          status: 'done',
          progress: 100,
        })
      } else {
        updateNode(imgNodeId, {
          label: result.error || '生成失败',
          status: 'error',
        })
      }
    }
  }, [addNode, addEdgeBetween, updateNode, getNode])

  const pendingPromptGenerate = useCanvasStore((s) => s.pendingPromptGenerate)
  useEffect(() => {
    if (!pendingPromptGenerate) return
    const { nodeId, prompt, refImages } = pendingPromptGenerate
    useCanvasStore.getState().setPendingPromptGenerate(null)
    handlePromptNodeGenerate(nodeId, prompt, refImages)
  }, [pendingPromptGenerate, handlePromptNodeGenerate])

  // Double-click detection on pane
  const lastPaneClickRef = useRef(0)
  const DBL_CLICK_THRESHOLD = 300

  // ---- Handlers ----

  const handlePaneClick = useCallback((_event: React.MouseEvent) => {
    setSelectedNode(null)
    setCtxMenu(null)

    // Manual double-click detection
    const now = Date.now()
    if (now - lastPaneClickRef.current < DBL_CLICK_THRESHOLD) {
      lastPaneClickRef.current = 0
      // 收集当前选中节点中的图片 URL 作为参考图
      const refImages: string[] = []
      for (const nid of selectedNodeIds) {
        const n = getNode(nid)
        const d = n?.data as Record<string, unknown> | undefined
        if (d?.imageUrl) refImages.push(String(d.imageUrl))
      }
      setPromptModal({
        open: true,
        title: refImages.length ? `AI 文生图（${refImages.length} 张参考）` : 'AI 文生图',
        initialPrompt: '',
        refImages: refImages.length ? refImages : undefined,
        sourceNodeIds: refImages.length ? selectedNodeIds : undefined,
      })
    } else {
      lastPaneClickRef.current = now
    }
  }, [setSelectedNode, selectedNodeIds, getNode])

  const handleNodeContextMenu = useCallback((event: React.MouseEvent, node: Node) => {
    event.preventDefault()
    event.stopPropagation()
    setSelectedNode(node.id)
    setCtxMenu({
      x: (event as unknown as MouseEvent).clientX,
      y: (event as unknown as MouseEvent).clientY,
      nodeType: node.type || 'image',
      nodeId: node.id,
    })
  }, [setSelectedNode])

  // Prompt modal submit — 支持参考图片 + 自动连线
  const handlePromptSubmit = useCallback(async (prompt: string, count: number, size: string, referenceImages?: string[], sourceNodeIds?: string[]) => {
    const viewportCenter = { x: window.innerWidth / 2 - 140, y: window.innerHeight / 2 - 100 }

    // Create a prompt node
    const promptNodeId = addNode('prompt', { x: viewportCenter.x - 200, y: viewportCenter.y }, {
      promptText: prompt,
      label: prompt.slice(0, 30),
    })

    // Connect reference image nodes to the prompt node
    if (sourceNodeIds && sourceNodeIds.length > 0) {
      for (const srcId of sourceNodeIds) {
        addEdgeBetween(srcId, promptNodeId)
      }
    }

    // Pass all reference images (single as string, multiple as array — matches GPT Image behavior)
    const refImages = referenceImages && referenceImages.length > 0
      ? (referenceImages.length === 1 ? referenceImages[0] : referenceImages)
      : undefined

    // Generate N images
    for (let i = 0; i < count; i++) {
      const imgNodeId = addNode('image', {
        x: viewportCenter.x + (i - (count - 1) / 2) * 320,
        y: viewportCenter.y + 220,
      }, {
        label: `生成中...`,
        status: 'generating',
        progress: 0,
      })

      addEdgeBetween(promptNodeId, imgNodeId)

      const result = await api.generate({
        template: 'txt2img',
        prompt,
        n: 1,
        size,
        image: refImages,
      })

      if (result.ok && result.images?.[0]) {
        updateNode(imgNodeId, {
          imageUrl: result.images[0],
          label: prompt.slice(0, 25),
          status: 'done',
          progress: 100,
        })
      } else {
        updateNode(imgNodeId, {
          label: result.error || '生成失败',
          status: 'error',
        })
      }
    }
  }, [addNode, addEdgeBetween, updateNode])

  // Node context menu actions
  const handleContextAction = useCallback(async (action: string) => {
    const nodeId = ctxMenu?.nodeId
    if (!nodeId) return

    const node = getNode(nodeId)
    if (!node) return

    const nodeData = node.data as Record<string, unknown> | undefined

    switch (action) {
      case 'fission': {
        const promptText = String(nodeData?.promptText || nodeData?.label || '')
        setPromptModal({
          open: true,
          title: '裂变变体',
          initialPrompt: promptText,
          sourceNodeId: nodeId,
        })
        break
      }

      case 'txt2img': {
        const refImg = String(nodeData?.imageUrl || '')
        setPromptModal({
          open: true,
          title: '以此为参考生图',
          initialPrompt: '',
          sourceNodeId: nodeId,
          refImages: refImg ? [refImg] : undefined,
        })
        break
      }

      case 'remove_bg':
      case 'outpaint':
      case 'img2video': {
        const imgUrl = String(nodeData?.imageUrl || '')
        if (!imgUrl) return

        const pos = { x: node.position.x + 350, y: node.position.y }
        const newNodeId = addNode(
          action === 'img2video' ? 'video' : 'image',
          pos,
          { label: `${action}中...`, status: 'generating' }
        )
        addEdgeBetween(nodeId, newNodeId)

        const result = await api.generate({
          template: action as 'remove_bg' | 'outpaint' | 'img2video',
          image: imgUrl,
          prompt: '',
        })

        if (result.ok && result.images?.[0]) {
          updateNode(newNodeId, { imageUrl: result.images[0], label: action, status: 'done' })
        } else {
          updateNode(newNodeId, { label: result.error || '失败', status: 'error' })
        }
        break
      }

      case 'generate_from_prompt': {
        const promptText = String(nodeData?.promptText || '')
        if (!promptText) return
        setPromptModal({
          open: true,
          title: '用此 Prompt 生图',
          initialPrompt: promptText,
          sourceNodeId: nodeId,
        })
        break
      }

      case 'capture_frame': {
        updateNode(nodeId, { label: '首帧截取中...', status: 'generating' })
        updateNode(nodeId, { label: '视频', status: 'done' })
        break
      }

      case 'save': {
        const urlToSave = String(nodeData?.imageUrl || nodeData?.videoUrl || '')
        if (!urlToSave) return
        const name = String(nodeData?.label || '下载')
        api.saveImage(urlToSave, name)
        break
      }

      case 'storyboard': {
        const videoUrl = String(nodeData?.videoUrl || '')
        const videoPath = String(nodeData?.filePath || '')
        if (!videoUrl && !videoPath) return
        updateNode(nodeId, { label: '分镜生成中...', status: 'generating' })
        const storyResult = await api.storyboard(videoPath || videoUrl)
        if (storyResult.ok && storyResult.image) {
          const storyNodeId = addNode('image', {
            x: node.position.x + 350,
            y: node.position.y,
          }, {
            imageUrl: String(storyResult.image),
            label: '十六宫格分镜',
            status: 'done',
          })
          addEdgeBetween(nodeId, storyNodeId)
          updateNode(nodeId, { label: String(nodeData?.label || '视频'), status: 'done' })
        } else {
          updateNode(nodeId, { label: '分镜失败', status: 'error' })
        }
        break
      }

      case 'copy': {
        addNode(node.type || 'image', {
          x: node.position.x + 50,
          y: node.position.y + 50,
        }, { ...nodeData, label: String(nodeData?.label || '') + ' (副本)' })
        break
      }

      case 'delete':
        deleteNode(nodeId)
        break
    }
  }, [ctxMenu, getNode, addNode, updateNode, deleteNode, addEdgeBetween])

  // Toolbar actions
  const handleAddPrompt = useCallback(() => {
    const center = { x: window.innerWidth / 2 - 140, y: window.innerHeight / 2 - 80 }
    addNode('prompt', center, { label: '✏️ Prompt' })
  }, [addNode])

  const handleAddNote = useCallback(() => {
    const center = { x: window.innerWidth / 2 - 90, y: window.innerHeight / 2 - 60 }
    addNode('note', center, { label: '📝 便签' })
  }, [addNode])

  const handleUploadImage = useCallback(async () => {
    const files = await api.pickImage(false)
    if (!files || files.length === 0) return

    const filePath = Array.isArray(files) ? files[0] : files
    const result = await api.uploadFile(filePath as string)

    if (result.ok && result.data_url) {
      const center = { x: window.innerWidth / 2 - 140, y: window.innerHeight / 2 - 100 }
      addNode('image', center, {
        imageUrl: String(result.data_url),
        label: String(result.filename || '上传图片'),
        status: 'done',
        filePath: filePath,
      })
    }
  }, [addNode])

  const handleUploadVideo = useCallback(async () => {
    const files = await api.pickImage(false)
    if (!files || files.length === 0) return

    const filePath = Array.isArray(files) ? files[0] : files
    const result = await api.uploadFile(filePath as string)

    if (result.ok && result.data_url) {
      const center = { x: window.innerWidth / 2 - 140, y: window.innerHeight / 2 - 80 }
      const rType = String(result.type || '')
      addNode(
        rType === 'video' ? 'video' : 'image',
        center,
        {
          [rType === 'video' ? 'videoUrl' : 'imageUrl']: String(result.data_url),
          label: String(result.filename || '上传文件'),
          status: 'done',
          filePath: filePath,
        }
      )
    }
  }, [addNode])

  const handleClearCanvas = useCallback(() => {
    useCanvasStore.getState().setNodes([])
    useCanvasStore.getState().setEdges([])
    setProjectName('')
    setProjectId('')
  }, [])

  // Save/Load project handlers
  const handleSaveProject = useCallback(() => {
    setShowSaveModal(true)
  }, [])

  const handleSaveConfirm = useCallback(async (name: string) => {
    const state = {
      nodes: useCanvasStore.getState().nodes,
      edges: useCanvasStore.getState().edges,
      nodeIdCounter: useCanvasStore.getState().nodeIdCounter,
    }
    const stateJson = JSON.stringify(state)
    const result = await api.saveProject(name, stateJson, projectId)
    if (result?.ok) {
      const newId = result.project_id || projectId
      setProjectName(name)
      if (result.project_id) setProjectId(result.project_id)
      // Also update auto-save with project metadata
      const draftState = { ...state, _projectName: name, _projectId: newId }
      api.saveState(JSON.stringify(draftState))
    }
    setShowSaveModal(false)
  }, [projectId])

  const handleLoadProject = useCallback(() => {
    setShowLoadModal(true)
  }, [])

  const handleLoadConfirm = useCallback(async (loadId: string) => {
    const result = await api.loadProject(loadId)
    if (result?.ok && result.data) {
      const data = result.data as { nodes?: Node[]; edges?: Edge[]; nodeIdCounter?: number }
      if (data.nodes?.length) useCanvasStore.getState().setNodes(data.nodes)
      else useCanvasStore.getState().setNodes([])
      if (data.edges?.length) useCanvasStore.getState().setEdges(data.edges)
      else useCanvasStore.getState().setEdges([])
      if (typeof data.nodeIdCounter === 'number') {
        useCanvasStore.setState({ nodeIdCounter: data.nodeIdCounter })
      }
      const name = result.name || ''
      setProjectName(name)
      setProjectId(loadId)
      // Update auto-save with metadata
      const draftState = { ...data, _projectName: name, _projectId: loadId }
      api.saveState(JSON.stringify(draftState))
    }
    setShowLoadModal(false)
  }, [])

  // Drag-and-drop file upload
  const handleDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault()
    event.stopPropagation()
    if (event.dataTransfer) {
      event.dataTransfer.dropEffect = 'copy'
    }
  }, [])

  const handleDragEnter = useCallback((event: React.DragEvent) => {
    event.preventDefault()
    event.stopPropagation()
    dragCounterRef.current++
    if (event.dataTransfer?.types.includes('Files')) {
      setDragOver(true)
    }
  }, [])

  const handleDragLeave = useCallback((event: React.DragEvent) => {
    event.preventDefault()
    event.stopPropagation()
    dragCounterRef.current--
    if (dragCounterRef.current <= 0) {
      dragCounterRef.current = 0
      setDragOver(false)
    }
  }, [])

  const handleDrop = useCallback(async (event: React.DragEvent) => {
    event.preventDefault()
    event.stopPropagation()
    setDragOver(false)
    dragCounterRef.current = 0

    const files = event.dataTransfer?.files
    if (!files || files.length === 0) return

    for (let i = 0; i < files.length; i++) {
      const file = files[i]
      const isVideo = file.type.startsWith('video/')
      const isImage = file.type.startsWith('image/')
      if (!isVideo && !isImage) continue

      const rect = (event.target as HTMLElement).getBoundingClientRect()
      const center = {
        x: event.clientX - rect.left - 140,
        y: event.clientY - rect.top - 100,
      }

      const reader = new FileReader()
      const result = await new Promise<string>((resolve) => {
        reader.onload = () => resolve(reader.result as string)
        reader.readAsDataURL(file)
      })

      addNode(
        isVideo ? 'video' : 'image',
        center,
        {
          [isVideo ? 'videoUrl' : 'imageUrl']: result,
          label: file.name,
          status: 'done',
        }
      )
    }
  }, [addNode])

  // Keyboard shortcuts
  const handleKeyDown = useCallback((event: React.KeyboardEvent) => {
    if (event.target !== event.currentTarget) return

    // Ctrl+Z / Ctrl+Y for undo/redo
    if (event.ctrlKey && event.key === 'z') {
      event.preventDefault()
      useCanvasStore.getState().undo()
      return
    }
    if (event.ctrlKey && event.key === 'y') {
      event.preventDefault()
      useCanvasStore.getState().redo()
      return
    }

    switch (event.key) {
      case 'p':
        handleAddPrompt()
        break
      case 'n':
        handleAddNote()
        break
      case 'Delete':
      case 'Backspace':
        if (selectedNodeId) {
          deleteNode(selectedNodeId)
          setSelectedNode(null)
        }
        break
      case 'Escape':
        setCtxMenu(null)
        break
    }
  }, [selectedNodeId, deleteNode, setSelectedNode, handleAddPrompt, handleAddNote])

  // Fission submit handler
  const handleFissionSubmit = useCallback(async (prompt: string, count: number, _size: string) => {
    const sourceNodeId = promptModal.sourceNodeId
    if (!sourceNodeId) return

    const node = getNode(sourceNodeId)
    const nodeData = node?.data as Record<string, unknown> | undefined
    const imageUrl = String(nodeData?.imageUrl || '')

    if (!imageUrl) return

    const result = await api.fission(imageUrl, prompt, count)

    const baseX = node!.position.x
    const baseY = node!.position.y + 300
    const radius = 250
    const angleStep = (Math.PI * 2) / count

    for (let i = 0; i < count; i++) {
      const angle = -Math.PI / 2 + angleStep * i
      const x = baseX + Math.cos(angle) * radius
      const y = baseY + Math.sin(angle) * radius

      const imgNodeId = addNode('image', { x, y }, {
        label: `变体 ${i + 1}`,
        status: 'generating',
        parentNodeId: sourceNodeId,
      })

      addEdgeBetween(sourceNodeId, imgNodeId)

      if (result.ok && result.images?.[i]) {
        updateNode(imgNodeId, {
          imageUrl: result.images[i],
          label: `变体 ${i + 1}`,
          status: 'done',
          progress: 100,
        })
      } else {
        updateNode(imgNodeId, { label: '失败', status: 'error' })
      }
    }
  }, [promptModal.sourceNodeId, getNode, addNode, addEdgeBetween, updateNode])

  const handleModalSubmit = useCallback((prompt: string, count: number, size: string) => {
    if (promptModal.sourceNodeId && promptModal.title?.includes('裂变')) {
      handleFissionSubmit(prompt, count, size)
    } else {
      handlePromptSubmit(prompt, count, size, promptModal.refImages, promptModal.sourceNodeIds)
    }
  }, [promptModal, handleFissionSubmit, handlePromptSubmit])

  return (
    <div
      className="w-full h-full bg-canvas-bg relative"
      onKeyDown={handleKeyDown}
      onDragOver={handleDragOver}
      onDragEnter={handleDragEnter}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      tabIndex={0}
    >
      {dragOver && (
        <div className="absolute inset-0 z-50 flex items-center justify-center bg-canvas-accent/10 border-2 border-dashed border-canvas-accent rounded-2xl m-4 pointer-events-none">
          <div className="text-center text-canvas-accent">
            <div className="text-4xl mb-2">+</div>
            <div className="text-lg font-semibold">释放以上传文件</div>
          </div>
        </div>
      )}
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onPaneClick={handlePaneClick}
        onNodeContextMenu={handleNodeContextMenu}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView={false}
        deleteKeyCode={['Delete', 'Backspace']}
        multiSelectionKeyCode="Shift"
        className="bg-canvas-bg"
      >
        <Background color="#2a2a4a" gap={20} />
        <Controls className="!bg-white !border-gray-200 !rounded-xl [&>button]:!border-gray-200 [&>button]:!bg-white [&>button]:!text-gray-600 [&>button]:hover:!bg-gray-100 [&>button]:!fill-gray-600 [&>button>svg]:!fill-gray-600" />
        <MiniMap
          className="!bg-gray-100 !border-gray-200 !rounded-lg"
          nodeColor={(n: Node) => {
            switch (n.type) {
              case 'image': return '#e94560'
              case 'video': return '#22c55e'
              case 'prompt': return '#eab308'
              case 'note': return '#22c55e'
              default: return '#6b7280'
            }
          }}
        />
      </ReactFlow>

      <Toolbar
        onAddPrompt={handleAddPrompt}
        onAddNote={handleAddNote}
        onUploadImage={handleUploadImage}
        onUploadVideo={handleUploadVideo}
        onZoomIn={() => zoomIn()}
        onZoomOut={() => zoomOut()}
        onFitView={() => fitView({ padding: 0.2 })}
        onClearCanvas={handleClearCanvas}
        onSaveProject={handleSaveProject}
        onLoadProject={handleLoadProject}
        projectName={projectName}
      />

      <SelectionToolbar
        imageCount={selectedImageNodes.length}
        onGenerate={handleSelectionGenerate}
      />

      <PromptModal
        isOpen={promptModal.open}
        initialPrompt={promptModal.initialPrompt}
        title={promptModal.title}
        refImages={promptModal.refImages}
        onClose={() => setPromptModal({ open: false })}
        onSubmit={handleModalSubmit}
      />

      {showSaveModal && (
        <SaveProjectModal
          onSave={handleSaveConfirm}
          onClose={() => setShowSaveModal(false)}
        />
      )}

      {showLoadModal && (
        <LoadProjectModal
          onLoad={handleLoadConfirm}
          onClose={() => setShowLoadModal(false)}
        />
      )}

      {ctxMenu && (
        <NodeContextMenu
          x={ctxMenu.x}
          y={ctxMenu.y}
          nodeType={ctxMenu.nodeType}
          nodeId={ctxMenu.nodeId}
          onClose={() => setCtxMenu(null)}
          onAction={handleContextAction}
        />
      )}
    </div>
  )
}
