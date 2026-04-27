import { useState } from 'react'

function DocIcon({ className = 'w-[11px] h-[11px]' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  )
}

export default function SourceCitations({ sources = [] }) {
  const [active, setActive] = useState(null)
  if (!sources || sources.length === 0) return null

  return (
    <div className="mt-3 pt-3 border-t border-[rgba(60,80,140,0.10)]">
      <div className="flex items-center gap-1.5 text-[10px] uppercase tracking-[0.08em] font-medium text-ink-500 font-mono mb-2">
        <span className="w-[3px] h-[3px] rounded-full bg-brand-500" />
        <span>Sources</span>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {sources.map((s, i) => {
          const isActive = active === i
          return (
            <button
              key={`${s.source}-${i}`}
              type="button"
              onClick={() => setActive(isActive ? null : i)}
              title={s.snippet}
              className={
                'inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11.5px] font-mono font-medium border transition-all duration-200 ' +
                (isActive
                  ? 'bg-[#185FA5] text-white border-[#185FA5] shadow-[0_4px_12px_-3px_rgba(24,95,165,0.45)]'
                  : 'bg-[#E6F1FB] text-[#0C447C] border-[#B5D4F4] hover:bg-[#D6E7F8] hover:border-[#85B7EB] hover:-translate-y-px hover:shadow-[0_4px_10px_-4px_rgba(91,124,250,0.3)]')
              }
            >
              <DocIcon />
              <span>{s.source}</span>
              {s.score != null && (
                <span className="opacity-75 text-[10.5px]">{Number(s.score).toFixed(2)}</span>
              )}
            </button>
          )
        })}
      </div>
      {active !== null && sources[active] && (
        <div className="mt-2.5 px-3 py-2.5 bg-canvas-100 border border-[rgba(60,80,140,0.10)] rounded-[9px] text-[11.5px] font-mono text-ink-600 whitespace-pre-wrap break-words leading-[1.5] animate-rise">
          {sources[active].snippet}
        </div>
      )}
    </div>
  )
}
