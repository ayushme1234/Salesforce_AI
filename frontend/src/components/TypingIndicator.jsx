export default function TypingIndicator({ label = 'Thinking…' }) {
  return (
    <div className="flex items-center gap-2.5 text-ink-600 text-[13px] py-0.5">
      <div className="flex gap-[3px]">
        <span className="w-1.5 h-1.5 rounded-full bg-brand-500 animate-bounce-dot" />
        <span className="w-1.5 h-1.5 rounded-full bg-accent-violet animate-bounce-dot" style={{ animationDelay: '150ms' }} />
        <span className="w-1.5 h-1.5 rounded-full bg-accent-cyan animate-bounce-dot" style={{ animationDelay: '300ms' }} />
      </div>
      <span>{label}</span>
    </div>
  )
}
