import { useState } from 'react'

const STEP_STYLES = {
  thought: {
    label: 'thought',
    badge: 'bg-[#FAEEDA] text-[#854F0B] border-[#F5D49A]',
    showDot: false,
  },
  tool_use: {
    label: 'tool',
    badge: 'bg-[#E6F1FB] text-[#0C447C] border-[#B5D4F4]',
    showDot: true,
  },
  tool_result: {
    label: 'result',
    badge: 'bg-[#E1F5EE] text-[#085041] border-[#A8DDC0]',
    showDot: false,
  },
  error: {
    label: 'error',
    badge: 'bg-[#FCEBEB] text-[#791F1F] border-[#F4B5B5]',
    showDot: false,
  },
}

function ChevIcon({ open }) {
  return (
    <svg
      className={'w-3.5 h-3.5 text-ink-500 transition-transform duration-200 ' + (open ? 'rotate-90' : '')}
      viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"
    >
      <polyline points="9 18 15 12 9 6" />
    </svg>
  )
}

function TraceStep({ step }) {
  const cfg = STEP_STYLES[step.type] || STEP_STYLES.thought

  return (
    <div className="flex gap-2.5 items-start py-1.5 animate-step-in">
      <span
        className={
          'shrink-0 inline-flex items-center gap-1 text-[10px] font-medium uppercase tracking-[0.06em] px-2 py-[3px] rounded-md font-mono whitespace-nowrap border ' +
          cfg.badge
        }
      >
        {cfg.showDot && (
          <span className="w-[5px] h-[5px] rounded-full bg-[#185FA5] animate-tool-blink" />
        )}
        {cfg.label}
      </span>
      <div className="flex-1 min-w-0 text-[12px] leading-[1.55] text-ink-700">
        {step.type === 'tool_use' ? (
          <div>
            <div className="font-mono font-medium text-brand-600 text-[12px]">
              {step.tool}()
            </div>
            <div className="font-mono text-ink-500 text-[11.5px] mt-0.5 break-words">
              {step.input || '(no input)'}
            </div>
          </div>
        ) : step.type === 'tool_result' ? (
          <div className="relative font-mono text-ink-600 text-[11px] whitespace-pre-wrap break-words bg-canvas-100 px-2.5 py-1.5 rounded-md border border-[rgba(60,80,140,0.08)] max-h-[120px] overflow-hidden">
            {step.text}
            <div className="pointer-events-none absolute left-0 right-0 bottom-0 h-6 bg-gradient-to-b from-transparent to-canvas-100" />
          </div>
        ) : (
          <div className="whitespace-pre-wrap break-words">{step.text}</div>
        )}
      </div>
    </div>
  )
}

export default function AgentTrace({ trace = [], streaming = false }) {
  const [open, setOpen] = useState(true)

  if (!trace.length && !streaming) return null

  return (
    <div className="mb-2.5 border border-[rgba(60,80,140,0.12)] rounded-xl glass-soft overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className={
          'w-full flex items-center gap-2 px-3.5 py-2.5 text-left transition-colors ' +
          (streaming ? 'text-brand-600' : 'text-ink-600') +
          ' hover:bg-[rgba(60,80,140,0.04)]'
        }
      >
        <ChevIcon open={open} />
        <span className="text-[12px] font-medium">Agent reasoning</span>
        <span className="ml-auto text-[11px] font-mono text-ink-500">
          {streaming ? (
            <span className="inline-flex items-center gap-1.5 text-brand-600 font-medium">
              <span className="w-[5px] h-[5px] rounded-full bg-brand-500 animate-tool-blink" />
              running
            </span>
          ) : (
            `${trace.length} step${trace.length === 1 ? '' : 's'}`
          )}
        </span>
      </button>
      {open && (
        <div className="px-3.5 pb-2.5 pt-1 border-t border-[rgba(60,80,140,0.08)] bg-white/40">
          {trace.map((step, i) => (
            <TraceStep key={i} step={step} />
          ))}
        </div>
      )}
    </div>
  )
}
