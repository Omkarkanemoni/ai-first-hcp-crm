import LogInteractionForm from './components/LogInteractionForm'
import ChatAssistant from './components/ChatAssistant'

export default function App() {
  return (
    <div className="app-shell">
      <div className="app-title">AI-First CRM · HCP Module</div>
      <div className="screen">
        <LogInteractionForm />
        <ChatAssistant />
      </div>
    </div>
  )
}
