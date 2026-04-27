import { useCallback, useState } from 'react'
import { useStreamingResponse } from './useStreamingResponse'

/**
 * useChat — central chat state.
 *
 * Each message:
 *   { id, role: 'user' | 'assistant', content, trace?, sources?, streaming? }
 *
 * trace entries have shape:
 *   { type: 'thought' | 'tool_use' | 'tool_result' | 'error', text?, tool?, input? }
 */
export function useChat() {
  const [messages, setMessages] = useState([])
  const { start, stop, isStreaming, error } = useStreamingResponse()

  const sendMessage = useCallback(
    async (text) => {
      const trimmed = text.trim()
      if (!trimmed) return

      const userMsg = {
        id: crypto.randomUUID(),
        role: 'user',
        content: trimmed,
      }

      const assistantId = crypto.randomUUID()
      const assistantMsg = {
        id: assistantId,
        role: 'assistant',
        content: '',
        trace: [],
        sources: [],
        streaming: true,
      }

      // Build history payload BEFORE adding the new user message to local state,
      // so we don't send duplicates.
      const history = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }))

      setMessages((prev) => [...prev, userMsg, assistantMsg])

      const updateAssistant = (updater) =>
        setMessages((prev) =>
          prev.map((m) => (m.id === assistantId ? updater(m) : m))
        )

      await start({
        message: trimmed,
        history,
        onEvent: (evt) => {
          switch (evt.type) {
            case 'thought':
              updateAssistant((m) => ({
                ...m,
                trace: [...m.trace, { type: 'thought', text: evt.text }],
              }))
              break
            case 'tool_use':
              updateAssistant((m) => ({
                ...m,
                trace: [
                  ...m.trace,
                  { type: 'tool_use', tool: evt.tool, input: evt.input },
                ],
              }))
              break
            case 'tool_result':
              updateAssistant((m) => ({
                ...m,
                trace: [...m.trace, { type: 'tool_result', text: evt.text }],
              }))
              break
            case 'final_answer':
              updateAssistant((m) => ({
                ...m,
                content: evt.text,
              }))
              break
            case 'sources':
              updateAssistant((m) => ({
                ...m,
                sources: evt.sources || [],
              }))
              break
            case 'error':
              updateAssistant((m) => ({
                ...m,
                trace: [...m.trace, { type: 'error', text: evt.text }],
                content:
                  m.content ||
                  '⚠️ The agent ran into an error. Check the trace above for details.',
              }))
              break
            case 'done':
              updateAssistant((m) => ({ ...m, streaming: false }))
              break
            default:
              break
          }
        },
      })

      // Safety: ensure streaming flag is cleared even if 'done' was missed.
      updateAssistant((m) => ({ ...m, streaming: false }))
    },
    [messages, start]
  )

  const clear = useCallback(() => setMessages([]), [])

  return {
    messages,
    sendMessage,
    isStreaming,
    error,
    stop,
    clear,
  }
}
