import { create } from "zustand";

interface ChatStore {
  activeConversationId: string | null;
  setActiveConversationId: (id: string | null) => void;
}

/**
 * The only piece of chat state that's genuinely global: which conversation
 * is open. Everything else (message history, streaming text) is either
 * server state (TanStack Query) or local to the component that owns it.
 */
export const useChatStore = create<ChatStore>((set) => ({
  activeConversationId: null,
  setActiveConversationId: (id) => set({ activeConversationId: id }),
}));
