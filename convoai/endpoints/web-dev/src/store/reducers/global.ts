import { TDeviceSelectItem } from "@/types"
import { createSlice, PayloadAction } from "@reduxjs/toolkit"

export interface InitialState {
  selectedMicrophone: TDeviceSelectItem
}

const getInitialState = (): InitialState => {
  return {
    selectedMicrophone: {
      deviceId: "",
      label: "",
      value: "",
    },
  }
}

export const globalSlice = createSlice({
  name: "global",
  initialState: getInitialState(),
  reducers: {
    setSelectedMicrophone: (state: { selectedMicrophone: TDeviceSelectItem }, action: PayloadAction<TDeviceSelectItem>) => {
      state.selectedMicrophone = action.payload
    }
  },
})

export const {
  setSelectedMicrophone,
} = globalSlice.actions

export default globalSlice.reducer
