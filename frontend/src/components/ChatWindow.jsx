import { useEffect, useRef, useState } from 'react'
import { useChat } from '../hooks/useChat'
import { checkHealth } from '../utils/api'
import MessageBubble from './MessageBubble'

const SAMPLE_PROMPTS = [
  { label: 'How do I create a validation rule on Opportunity?', icon: 'V', color: '#BA7517' },
  { label: 'Show me an Apex trigger that updates a contact when an opportunity closes.', icon: 'A', color: '#534AB7' },
  { label: 'Diagram the Salesforce trigger save order with all 17 steps.', icon: 'D', color: '#0F6E56' },
  { label: 'Show me an ER diagram of Account, Contact, Opportunity, and OpportunityLineItem.', icon: 'E', color: '#993C1D' },
]

function SparkIcon() {
  return (
    <svg className="w-[11px] h-[11px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" />
    </svg>
  )
}
function DocIcon() {
  return (
    <svg className="w-[11px] h-[11px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  )
}
function CodeIcon() {
  return (
    <svg className="w-[11px] h-[11px]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="16 18 22 12 16 6" />
      <polyline points="8 6 2 12 8 18" />
    </svg>
  )
}
function TrashIcon() {
  return (
    <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <polyline points="3 6 5 6 21 6" />
      <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
      <path d="M10 11v6M14 11v6" />
    </svg>
  )
}
function SendIcon() {
  return (
    <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="5" y1="12" x2="19" y2="12" />
      <polyline points="12 5 19 12 12 19" />
    </svg>
  )
}

function Header({ health, onClear, hasMessages }) {
  const reachable = health?.groq_configured
  const chunkCount = health?.chunk_count
  const statusText = health
    ? reachable
      ? `connected · ${chunkCount >= 0 ? chunkCount : 0} chunks`
      : 'groq key missing'
    : 'connecting…'

  return (
    <header className="relative z-10 glass border-b border-[rgba(60,80,140,0.10)] flex-shrink-0">
      <div className="px-5 py-3.5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="logo-sheen w-[38px] h-[38px] rounded-[11px] bg-brand-gradient flex items-center justify-center text-white text-[13px] font-medium shadow-brand-sm shrink-0">
            <span className="relative z-[2]">SF</span>
          </div>
          <div>
            <div className="text-[15px] font-medium text-ink-900 leading-tight">Salesforce AI Assistant</div>
            <div className="text-[11px] text-ink-600 leading-tight mt-[3px] font-mono tracking-[0.02em]">
              agentic rag · llama · chromadb
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <div
            className={
              'inline-flex items-center gap-1.5 px-2.5 py-[5px] rounded-full text-[11px] font-mono font-medium border ' +
              (reachable
                ? 'bg-[#E8F7EF] border-[#A8DDC0] text-[#0F6E56]'
                : 'bg-[#FCEBEB] border-[#F4B5B5] text-[#A32D2D]')
            }
          >
            <span
              className={
                'w-1.5 h-1.5 rounded-full ' +
                (reachable ? 'bg-[#1D9E75] animate-pulse-ring' : 'bg-[#A32D2D]')
              }
            />
            <span>{statusText}</span>
          </div>
          {hasMessages && (
            <button
              type="button"
              onClick={onClear}
              title="Clear conversation"
              className="w-8 h-8 rounded-[9px] bg-[rgba(60,80,140,0.04)] border border-[rgba(60,80,140,0.12)] text-ink-600 flex items-center justify-center transition-all hover:bg-[rgba(60,80,140,0.08)] hover:text-ink-900 hover:-translate-y-px hover:border-[rgba(60,80,140,0.20)]"
            >
              <TrashIcon />
            </button>
          )}
        </div>
      </div>
    </header>
  )
}

function EmptyState({ onPrompt }) {
  return (
    <div className="flex flex-col items-center justify-center min-h-full text-center py-6 animate-rise">
      <div className="hero-glow relative w-[78px] h-[78px] rounded-[20px] bg-brand-gradient flex items-center justify-center text-white text-[26px] font-medium mb-[18px] shadow-brand-lg">
        SF
      </div>
      <div className="text-[22px] font-medium text-ink-900 tracking-[-0.01em] mb-2">
        ask anything about{' '}
        <span className="bg-brand-gradient bg-clip-text text-transparent">Salesforce</span>
      </div>
      <div className="text-[13px] text-ink-600 max-w-[420px] mb-6 leading-[1.55]">
        I reason step-by-step, search a vector store of documentation, and cite every source.
      </div>
      <div className="flex flex-wrap justify-center gap-1.5 mb-[22px]">
        <span className="inline-flex items-center gap-1.5 px-2.5 py-[5px] rounded-full text-[11px] font-mono font-medium text-ink-600 bg-white border border-[rgba(60,80,140,0.15)]">
          <SparkIcon /> ReAct agent
        </span>
        <span className="inline-flex items-center gap-1.5 px-2.5 py-[5px] rounded-full text-[11px] font-mono font-medium text-ink-600 bg-white border border-[rgba(60,80,140,0.15)]">
          <DocIcon /> ChromaDB · cosine
        </span>
        <span className="inline-flex items-center gap-1.5 px-2.5 py-[5px] rounded-full text-[11px] font-mono font-medium text-ink-600 bg-white border border-[rgba(60,80,140,0.15)]">
          <CodeIcon /> Llama 3.3 · Groq
        </span>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 w-full max-w-[580px]">
        {SAMPLE_PROMPTS.map((p) => (
          <button
            key={p.label}
            type="button"
            onClick={() => onPrompt(p.label)}
            className="group relative text-left px-3.5 py-3 bg-white border border-[rgba(60,80,140,0.15)] rounded-[11px] text-[12.5px] text-ink-700 transition-all duration-200 hover:border-brand-500 hover:bg-brand-50 hover:-translate-y-0.5 hover:text-ink-900 hover:shadow-[0_6px_18px_-8px_rgba(91,124,250,0.3)] flex items-start gap-2.5 overflow-hidden"
          >
            <span className="absolute left-0 top-0 bottom-0 w-[2px] bg-brand-gradient opacity-0 group-hover:opacity-100 transition-opacity rounded-r-[1px]" />
            <span
              className="shrink-0 w-[22px] h-[22px] rounded-md flex items-center justify-center text-[11px] font-medium font-mono border"
              style={{
                background: `${p.color}18`,
                color: p.color,
                borderColor: `${p.color}40`,
              }}
            >
              {p.icon}
            </span>
            <span className="leading-[1.45]">{p.label}</span>
          </button>
        ))}
      </div>
    </div>
  )
}

export default function ChatWindow() {
  const { messages, sendMessage, isStreaming, stop, clear } = useChat()
  const [input, setInput] = useState('')
  const [health, setHealth] = useState(null)
  const scrollerRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    checkHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: 'error', groq_configured: false, chunk_count: -1 }))
  }, [])

  useEffect(() => {
    if (scrollerRef.current) {
      scrollerRef.current.scrollTop = scrollerRef.current.scrollHeight
    }
  }, [messages])

  useEffect(() => {
    if (!textareaRef.current) return
    textareaRef.current.style.height = 'auto'
    textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 120) + 'px'
  }, [input])

  const handleSubmit = (e) => {
    e?.preventDefault?.()
    if (!input.trim() || isStreaming) return
    sendMessage(input)
    setInput('')
  }
  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }
  const handlePrompt = (text) => {
    sendMessage(text)
  }

  return (
    <div className="relative w-full h-full overflow-hidden bg-canvas-50 flex flex-col">
      {/* Animated background — orbs + grid */}
      <div className="bg-orbs">
        <div className="bg-grid" />
        <div className="orb orb-a animate-float-a" />
        <div className="orb orb-b animate-float-b" />
        <div className="orb orb-c animate-float-c" />
      </div>

      <Header health={health} onClear={clear} hasMessages={messages.length > 0} />

      <div ref={scrollerRef} className="relative z-10 flex-1 overflow-y-auto thin-scroll">
        <div className="px-5 max-w-4xl mx-auto h-full">
          {messages.length === 0 ? (
            <EmptyState onPrompt={handlePrompt} />
          ) : (
            <div className="pb-2">
              {messages.map((m) => <MessageBubble key={m.id} message={m} />)}
            </div>
          )}
        </div>
      </div>

      <div className="relative z-10 glass border-t border-[rgba(60,80,140,0.10)] flex-shrink-0">
        <form onSubmit={handleSubmit} className="px-5 py-3.5 max-w-4xl mx-auto">
          <div className="flex items-end gap-2 bg-white border border-[rgba(60,80,140,0.18)] rounded-[14px] px-3.5 py-1.5 transition-all focus-within:border-brand-500 focus-within:shadow-glow-ring">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about Salesforce…"
              rows={1}
              disabled={isStreaming}
              className="flex-1 resize-none bg-transparent border-none outline-none text-ink-900 text-[14px] py-2 px-0 max-h-[120px] leading-[1.5] placeholder:text-ink-400 disabled:opacity-60"
            />
            {isStreaming ? (
              <button
                type="button"
                onClick={stop}
                title="Stop generating"
                className="shrink-0 w-[34px] h-[34px] rounded-[10px] bg-[#FCEBEB] border border-[#F4B5B5] text-[#A32D2D] flex items-center justify-center transition-all hover:bg-[#F8DADA] hover:border-[#E89090]"
              >
                <span className="block w-2.5 h-2.5 bg-current rounded-[2px]" />
              </button>
            ) : (
              <button
                type="submit"
                disabled={!input.trim()}
                className="shrink-0 w-[34px] h-[34px] rounded-[10px] bg-brand-gradient text-white flex items-center justify-center transition-all duration-200 shadow-brand-sm enabled:hover:-translate-y-px enabled:hover:scale-[1.04] enabled:hover:shadow-brand-md enabled:active:scale-[0.96] disabled:opacity-40 disabled:cursor-not-allowed disabled:bg-ink-300 disabled:bg-none disabled:shadow-none"
              >
                <SendIcon />
              </button>
            )}
          </div>
          <div className="mt-1.5 text-[10.5px] text-ink-500 text-center font-mono tracking-[0.02em]">
            <kbd className="bg-canvas-100 border border-[rgba(60,80,140,0.15)] rounded px-1.5 py-px text-[10px] text-ink-600">↵</kbd>
            <span className="mx-1">send</span>·
            <kbd className="bg-canvas-100 border border-[rgba(60,80,140,0.15)] rounded px-1.5 py-px text-[10px] text-ink-600 mx-1">shift</kbd>
            +
            <kbd className="bg-canvas-100 border border-[rgba(60,80,140,0.15)] rounded px-1.5 py-px text-[10px] text-ink-600 mx-1">↵</kbd>
            <span>newline</span>
          </div>
        </form>
      </div>
    </div>
  )
}
