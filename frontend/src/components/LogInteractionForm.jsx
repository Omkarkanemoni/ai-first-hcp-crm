import { useSelector, useDispatch } from 'react-redux'
import { updateField, submitInteraction } from '../store/interactionSlice'

const SENTIMENTS = [
  { key: 'Positive', label: 'Positive', cls: 'positive' },
  { key: 'Neutral', label: 'Neutral', cls: 'neutral' },
  { key: 'Negative', label: 'Negative', cls: 'negative' },
]

export default function LogInteractionForm() {
  const dispatch = useDispatch()
  const form = useSelector((s) => s.interaction.form)
  const status = useSelector((s) => s.interaction.status)

  const set = (field) => (e) =>
    dispatch(updateField({ field, value: e.target.value }))

  const handleSubmit = (e) => {
    e.preventDefault()
    dispatch(submitInteraction(form))
  }

  return (
    <form className="panel" onSubmit={handleSubmit}>
      <h2>Log HCP Interaction</h2>

      <div className="field-row">
        <div className="field">
          <label>HCP Name</label>
          <input value={form.hcp_name} onChange={set('hcp_name')} placeholder="Search or select HCP..." required />
        </div>
        <div className="field">
          <label>Interaction Type</label>
          <select value={form.interaction_type} onChange={set('interaction_type')}>
            <option>Meeting</option>
            <option>Call</option>
            <option>Email</option>
            <option>Conference</option>
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field">
          <label>Date</label>
          <input type="date" value={form.date} onChange={set('date')} />
        </div>
        <div className="field">
          <label>Time</label>
          <input type="time" value={form.time} onChange={set('time')} />
        </div>
      </div>

      <div className="field" style={{ marginBottom: 14 }}>
        <label>Attendees</label>
        <input value={form.attendees} onChange={set('attendees')} placeholder="Enter names or search..." />
      </div>

      <div className="field" style={{ marginBottom: 14 }}>
        <label>Topics Discussed</label>
        <textarea value={form.topics_discussed} onChange={set('topics_discussed')} placeholder="Enter key discussion points..." />
      </div>

      <div className="field" style={{ marginBottom: 14 }}>
        <label>Materials Shared / Samples Distributed</label>
        <div className="chip-list">
          {form.materials_shared.map((m, i) => <span className="chip" key={`m-${i}`}>{m}</span>)}
          {form.samples_distributed.map((s, i) => <span className="chip" key={`s-${i}`}>{s}</span>)}
          {form.materials_shared.length === 0 && form.samples_distributed.length === 0 && (
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>No materials added</span>
          )}
        </div>
      </div>

      <div className="field" style={{ marginBottom: 6 }}>
        <label>Observed / Inferred HCP Sentiment</label>
      </div>
      <div className="sentiment-row">
        {SENTIMENTS.map((s) => (
          <label key={s.key} className={`sentiment-option ${s.cls}`}>
            <input
              type="radio"
              name="sentiment"
              checked={form.sentiment === s.key}
              onChange={() => dispatch(updateField({ field: 'sentiment', value: s.key }))}
            />
            {s.label}
          </label>
        ))}
      </div>

      <div className="field" style={{ marginBottom: 14 }}>
        <label>Outcomes</label>
        <textarea value={form.outcomes} onChange={set('outcomes')} placeholder="Key outcomes or agreements..." />
      </div>

      <div className="field" style={{ marginBottom: 14 }}>
        <label>Follow-up Actions</label>
        <textarea value={form.follow_up_actions} onChange={set('follow_up_actions')} placeholder="Enter next steps or tasks..." />
      </div>

      <button className="btn btn-primary" type="submit" disabled={status === 'saving'}>
        {status === 'saving' ? 'Saving...' : 'Save Interaction'}
      </button>
    </form>
  )
}
