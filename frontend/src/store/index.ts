import { create } from 'zustand';
import type { User, Task, DashboardStats } from '@/types';

interface AppState {
  user: User | null;
  isAuthenticated: boolean;
  dashboardStats: DashboardStats | null;
  currentTask: Task | null;
  setUser: (user: User | null) => void;
  setAuthenticated: (value: boolean) => void;
  setDashboardStats: (stats: DashboardStats | null) => void;
  setCurrentTask: (task: Task | null) => void;
  logout: () => void;
}

export const useAppStore = create<AppState>((set) => ({
  user: null,
  isAuthenticated: false,
  dashboardStats: null,
  currentTask: null,
  setUser: (user) => set({ user }),
  setAuthenticated: (value) => set({ isAuthenticated: value }),
  setDashboardStats: (stats) => set({ dashboardStats: stats }),
  setCurrentTask: (task) => set({ currentTask: task }),
  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('user');
    set({ user: null, isAuthenticated: false });
  },
}));

interface WebSocketState {
  connected: boolean;
  taskUpdates: Record<string, any>;
  connect: (taskId: string) => void;
  disconnect: (taskId: string) => void;
  addUpdate: (taskId: string, data: any) => void;
}

export const useWebSocketStore = create<WebSocketState>((set, get) => ({
  connected: false,
  taskUpdates: {},
  connect: (taskId: string) => {
    const ws = new WebSocket(`ws://localhost:8000/ws/tasks/${taskId}`);
    ws.onopen = () => set({ connected: true });
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      set((state) => ({
        taskUpdates: {
          ...state.taskUpdates,
          [taskId]: data,
        },
      }));
    };
    ws.onclose = () => set({ connected: false });
  },
  disconnect: () => set({ connected: false }),
  addUpdate: (taskId: string, data: any) => set((state) => ({
    taskUpdates: {
      ...state.taskUpdates,
      [taskId]: data,
    },
  })),
}));
