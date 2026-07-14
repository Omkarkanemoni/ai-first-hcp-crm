import { useState, useRef, useEffect } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { addUserMessage, sendChatMessage } from '../store/chatSlice'

export default function ChatAssistant() {
  const dispatch = useDispatch()
  const messages = useSelector((s) => s.chat.messages)
  const status = useSelector((s) => s.chat.status)
  const [draft, setDraft] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight })
  }, [messages])

  const handleSend = () => {
    if (!draft.trim()) return
    dispatch(addUserMessage(draft))
    dispatch(sendChatMessage(draft))
    setDraft('')
  }

  return (
    <div className="panel chat-panel">
      <div className="chat-header">🤖 AI Assistant</div>
      <div className="chat-subheader">Log interaction via chat</div>

      <div className="chat-messages" ref={scrollRef}>
        {messages.map((m, i) => (
          <div key={i} className={`chat-bubble ${m.role}`}>{m.content}</div>
        ))}
        {status === 'thinking' && (
          <div className="chat-bubble assistant">Thinking...</div>
        )}
      </div>

      <div className="chat-input-row">
        <input
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder="Describe interaction..."
        />
        <button className="btn btn-primary" onClick={handleSend} disabled={status === 'thinking'}>
          Log
        </button>
      </div>
    </div>
  )
}
