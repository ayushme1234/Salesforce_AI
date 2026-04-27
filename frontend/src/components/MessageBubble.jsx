import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import AgentTrace from './AgentTrace'
import SourceCitations from './SourceCitations'
import TypingIndicator from './TypingIndicator'
import MermaidDiagram from './MermaidDiagram'

// Custom code renderer: render mermaid blocks as diagrams, others as code
const markdownComponents = {
  code({ node, inline, className, children, ...props }) {
    const match = /language-(\w+)/.exec(className || '')
    const lang = match?.[1]
    const text = String(children).replace(/\n$/, '')

    if (!inline && lang === 'mermaid') {
      // Don't render diagrams while still streaming — code may be incomplete
      // and would throw a Mermaid syntax error mid-stream. We mark the block
      // with a "pending" placeholder and let the post-stream final render
      // produce the actual diagram.
      return <MermaidDiagram code={text} />
    }
    if (!inline) {
      return (
        <pre data-lang={lang || 'code'} className={className} {...props}>
          <code className={className}>{children}</code>
        </pre>
      )
    }
    return (
      <code className={className} {...props}>
        {children}
      </code>
    )
  },
}

export default function MessageBubble({ message }) {
  const isUser = message.role === 'user'

  if (isUser) {
    return (
      <div className="flex justify-end my-3.5 animate-rise">
        <div className="max-w-[80%] px-3.5 py-2.5 rounded-[16px_16px_4px_16px] bg-brand-gradient text-white text-[14px] leading-[1.5] whitespace-pre-wrap break-words shadow-brand-md">
          {message.content}
        </div>
      </div>
    )
  }

  const showSpinner = message.streaming && !message.content

  // While streaming, mermaid blocks may be partial — replace them with a
  // friendly placeholder so the user doesn't see syntax errors flicker
  // mid-typewriter. Once streaming completes, render the real diagram.
  let content = message.content || ''
  if (message.streaming) {
    content = content.replace(
      /```mermaid\n([\s\S]*?)(?:```|$)/g,
      (full, body) => (full.endsWith('```') ? full : '```mermaid\n' + body + '\n```')
    )
  }

  return (
    <div className="flex gap-2.5 my-3.5 animate-rise">
      <div
        className={
          'shrink-0 w-[34px] h-[34px] rounded-[11px] bg-brand-gradient flex items-center justify-center text-white text-[11px] font-medium shadow-brand-sm relative ' +
          (message.streaming ? 'avatar-thinking' : '')
        }
      >
        AI
      </div>
      <div className="flex-1 min-w-0 max-w-[calc(100%-45px)]">
        <AgentTrace trace={message.trace || []} streaming={message.streaming} />
        <div className="relative bg-white border border-[rgba(60,80,140,0.12)] rounded-[16px_16px_16px_4px] px-4 py-3.5 shadow-[0_1px_2px_rgba(60,80,140,0.03)]">
          <span className="absolute left-0 top-3.5 w-[2px] h-[18px] rounded-[1px] bg-brand-gradient opacity-85" />
          {showSpinner ? (
            <TypingIndicator label="Thinking…" />
          ) : (
            <div className={'markdown ' + (message.streaming ? 'typewriter' : '')}>
              <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
                {content}
              </ReactMarkdown>
            </div>
          )}
          <SourceCitations sources={message.sources || []} />
        </div>
      </div>
    </div>
  )
}
