import { ReactFlowProvider } from '@xyflow/react'
import Canvas from './Canvas'

export default function App() {
  return (
    <ReactFlowProvider>
      <Canvas />
    </ReactFlowProvider>
  )
}
