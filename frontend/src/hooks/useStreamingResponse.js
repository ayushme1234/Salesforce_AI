import { useCallback, useRef, useState } from 'react'
import { postChatStream } from '../utils/api'

/**
 * useStreamingResponse
 *
 * Sends a chat request and parses the SSE stream from the backend.
 * Each SSE frame has the shape:
 *   event: <type>\n
 *   data:  {"type": "<type>", ...payload}\n\n
 *
 * The hook surfaces parsed events through `onEvent(eventObj)`.
 *
 * Event types from the backend:
 *   - thought       { text }
 *   - tool_use      { tool, input }
 *   - tool_result   { text }
 *   - final_answer  { text }
 *   - sources       { sources: [{source, page, snippet, score}] }
 *   - error         { text }
 *   - done          {}
 */
export function useStreamingResponse() {
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState(null)
  const abortRef = useRef(null)

  const start = useCallback(async ({ message, history, onEvent }) => {
    setError(null)
    setIsStreaming(true)

    const controller = new AbortController()
    abortRef.current = controller

    try {
      const res = await postChatStream({
        message,
        history,
        signal: controller.signal,
      })

      const reader = res.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })

        // SSE frames are separated by a blank line ("\n\n").
        let sepIdx
        while ((sepIdx = buffer.indexOf('\n\n')) >= 0) {
          const rawFrame = buffer.slice(0, sepIdx)
          buffer = buffer.slice(sepIdx + 2)

          // Each frame can have multiple lines: event:, data:, etc.
          const lines = rawFrame.split('\n')
          let dataLine = ''
          for (const line of lines) {
            if (line.startsWith('data:')) {
              dataLine += line.slice(5).trimStart()
            }
          }
          if (!dataLine) continue
          try {
            const evt = JSON.parse(dataLine)
            onEvent?.(evt)
            if (evt.type === 'done') {
              setIsStreaming(false)
              return
            }
          } catch (e) {
            console.warn('Failed to parse SSE frame:', dataLine, e)
          }
        }
      }
    } catch (e) {
      if (e.name !== 'AbortError') {
        console.error('Stream error', e)
        setError(e.message || String(e))
        onEvent?.({ type: 'error', text: e.message || String(e) })
      }
    } finally {
      setIsStreaming(false)
      abortRef.current = null
    }
  }, [])

  const stop = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort()
      abortRef.current = null
      setIsStreaming(false)
    }
  }, [])

  return { start, stop, isStreaming, error }
}
