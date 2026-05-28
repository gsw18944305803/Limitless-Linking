import { memo } from 'react'
import { EdgeProps, getBezierPath } from '@xyflow/react'

function BranchEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  style = {},
  animated,
}: EdgeProps) {
  const [edgePath] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  })

  return (
    <path
      id={id}
      style={{
        ...style,
        stroke: '#2563eb',
        strokeWidth: 2,
        strokeDasharray: animated ? '8 4' : 'none',
      }}
      className={animated ? 'animate-dash-flow' : ''}
      d={edgePath}
      fill="none"
    />
  )
}

export default memo(BranchEdge)
