import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../api/client'

const sessionId = `session-${Math.random().toString(36).slice(2)}`

export const sendChatMessage = createAsyncThunk(
  'chat/send',
  async (message) => {
    const { data } = await api.post('/chat', { session_id: sessionId, message })
    return data
  }
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    sessionId,
    messages: [
      {
        role: 'assistant',
        content: 'Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.',
      },
    ],
    status: 'idle',
  },
  reducers: {
    addUserMessage(state, action) {
      state.messages.push({ role: 'user', content: action.payload })
    },
  },
  extraReducers(builder) {
    builder
      .addCase(sendChatMessage.pending, (state) => { state.status = 'thinking' })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.status = 'idle'
        action.payload.tool_calls.forEach((tc) => {
          state.messages.push({ role: 'tool', content: `🛠 ${tc.tool}(${JSON.stringify(tc.args)})` })
        })
        state.messages.push({ role: 'assistant', content: action.payload.reply })
      })
      .addCase(sendChatMessage.rejected, (state) => {
        state.status = 'idle'
        state.messages.push({ role: 'assistant', content: 'Sorry, something went wrong reaching the agent.' })
      })
  },
})

export const { addUserMessage } = chatSlice.actions
export default chatSlice.reducer
