import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import api from '../api/client'

const initialForm = {
  hcp_name: '',
  interaction_type: 'Meeting',
  date: '',
  time: '',
  attendees: '',
  topics_discussed: '',
  materials_shared: [],
  samples_distributed: [],
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
}

export const submitInteraction = createAsyncThunk(
  'interaction/submit',
  async (form) => {
    const { data } = await api.post('/interactions', form)
    return data
  }
)

export const fetchInteractions = createAsyncThunk(
  'interaction/fetchAll',
  async () => {
    const { data } = await api.get('/interactions')
    return data
  }
)

const interactionSlice = createSlice({
  name: 'interaction',
  initialState: {
    form: initialForm,
    list: [],
    status: 'idle',
    lastSaved: null,
  },
  reducers: {
    updateField(state, action) {
      const { field, value } = action.payload
      state.form[field] = value
    },
    resetForm(state) {
      state.form = initialForm
    },
    applyAiSuggestions(state, action) {
      // merges structured fields extracted by the chat agent into the form
      state.form = { ...state.form, ...action.payload }
    },
  },
  extraReducers(builder) {
    builder
      .addCase(submitInteraction.pending, (state) => { state.status = 'saving' })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = 'idle'
        state.lastSaved = action.payload
        state.list.unshift(action.payload)
        state.form = initialForm
      })
      .addCase(submitInteraction.rejected, (state) => { state.status = 'error' })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.list = action.payload
      })
  },
})

export const { updateField, resetForm, applyAiSuggestions } = interactionSlice.actions
export default interactionSlice.reducer
