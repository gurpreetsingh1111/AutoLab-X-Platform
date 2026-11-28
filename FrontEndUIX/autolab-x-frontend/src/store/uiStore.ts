import { create } from "zustand";
import { devtools } from "zustand/middleware";

interface UIStore {
  sidebarOpen: boolean;
  darkMode: boolean;
  globalLoading: boolean;
  activeModal: string | null;
  toast: { message: string; type: "success" | "error" | "info" } | null;

  toggleSidebar: () => void;
  setDarkMode: (darkMode: boolean) => void;
  setGlobalLoading: (loading: boolean) => void;
  openModal: (modalName: string) => void;
  closeModal: () => void;
  showToast: (message: string, type: "success" | "error" | "info") => void;
  clearToast: () => void;
}

const useUIStore = create<UIStore>()(
  devtools(
    (set) => ({
      sidebarOpen: true,
      darkMode: true,
      globalLoading: false,
      activeModal: null,
      toast: null,

      toggleSidebar: () => set((state) => ({ sidebarOpen: !state.sidebarOpen })),
      setDarkMode: (darkMode) => set({ darkMode }),
      setGlobalLoading: (loading) => set({ globalLoading: loading }),
      openModal: (modalName) => set({ activeModal: modalName }),
      closeModal: () => set({ activeModal: null }),
      showToast: (message, type) => set({ toast: { message, type } }),
      clearToast: () => set({ toast: null }),
    }),
    { name: "UI Store" }
  )
);

export default useUIStore;