import { useEffect, useRef, useState } from 'react'

let counter = 0
const nextId = () => `mermaid-${Date.now()}-${++counter}`

export default function MermaidDiagram({ code }) {
  const containerRef = useRef(null)
  const [error, setError] = useState(null)
  const [svg, setSvg] = useState(null)
  const idRef = useRef(nextId())

  useEffect(() => {
    let cancelled = false
    const trimmed = (code || '').trim()
    if (!trimmed) return

    const render = async () => {
      // Wait for mermaid to be loaded (it's an async ESM import)
      let attempts = 0
      while (!window.mermaid && attempts < 50) {
        await new Promise((r) => setTimeout(r, 100))
        attempts++
      }
      if (!window.mermaid) {
        setError('Mermaid library failed to load')
        return
      }
      try {
        const { svg: out } = await window.mermaid.render(idRef.current, trimmed)
        if (!cancelled) {
          setSvg(out)
          setError(null)
        }
      } catch (e) {
        if (!cancelled) setError(e?.message || 'Diagram render failed')
      }
    }
    render()
    return () => {
      cancelled = true
    }
  }, [code])

  if (error) {
    return (
      <div className="my-3 px-3.5 py-2.5 rounded-[10px] border border-[#F4B5B5] bg-[#FCEBEB] text-[#A32D2D] text-[12px] font-mono">
        Diagram error: {error}
        <details className="mt-1.5 text-[11px] opacity-75">
          <summary className="cursor-pointer">show source</summary>
          <pre className="mt-1.5 whitespace-pre-wrap">{code}</pre>
        </details>
      </div>
    )
  }

  if (!svg) {
    return (
      <div className="my-3 px-3.5 py-3 rounded-[10px] border border-[rgba(60,80,140,0.12)] bg-[rgba(255,255,255,0.6)] text-[#5B6885] text-[12px] flex items-center gap-2">
        <span className="inline-block w-3 h-3 rounded-full bg-brand-gradient animate-pulse" />
        Rendering diagram…
      </div>
    )
  }

  return (
    <div
      ref={containerRef}
      className="my-3 px-3 py-3 rounded-[12px] border border-[rgba(60,80,140,0.12)] bg-white overflow-x-auto"
      // Mermaid produces trusted SVG from text we control. Safe to inject.
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  )
}
