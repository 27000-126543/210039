import axios from 'axios';
import type {
  User,
  Task,
  TaskDetail,
  ComputationLog,
  AdjustmentLog,
  EnergyProfilePoint,
  MutationRecommendation,
  APIResponse,
  PaginatedResponse,
  DashboardStats,
} from '@/types';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: async (username: string, password: string) => {
    const response = await api.post<APIResponse<{
      access_token: string;
      refresh_token: string;
      expires_in: number;
      user: User;
    }>>('/auth/login', { username, password });
    return response.data;
  },

  register: async (data: { username: string; email: string; password: string; full_name?: string }) => {
    const response = await api.post<APIResponse<User>>('/auth/register', data);
    return response.data;
  },

  getCurrentUser: async () => {
    const response = await api.get<APIResponse<User>>('/auth/me');
    return response.data;
  },
};

export const taskAPI = {
  getTasks: async (page = 1, pageSize = 20, status?: string) => {
    const params = new URLSearchParams();
    params.append('page', page.toString());
    params.append('page_size', pageSize.toString());
    if (status) params.append('status', status);
    
    const response = await api.get<APIResponse<PaginatedResponse<Task>>>(`/tasks?${params.toString()}`);
    return response.data;
  },

  getTask: async (taskId: string) => {
    const response = await api.get<APIResponse<TaskDetail>>(`/tasks/${taskId}`);
    return response.data;
  },

  createTask: async (data: Partial<Task>) => {
    const response = await api.post<APIResponse<Task>>('/tasks', data);
    return response.data;
  },

  updateTask: async (taskId: string, data: Partial<Task>) => {
    const response = await api.put<APIResponse<Task>>(`/tasks/${taskId}`, data);
    return response.data;
  },

  deleteTask: async (taskId: string) => {
    const response = await api.delete<APIResponse<boolean>>(`/tasks/${taskId}`);
    return response.data;
  },

  submitTask: async (taskId: string) => {
    const response = await api.post<APIResponse<Task>>(`/tasks/${taskId}/submit`);
    return response.data;
  },

  getTaskLogs: async (taskId: string, limit = 100) => {
    const response = await api.get<APIResponse<ComputationLog[]>>(`/tasks/${taskId}/logs?limit=${limit}`);
    return response.data;
  },

  getTaskAdjustments: async (taskId: string) => {
    const response = await api.get<APIResponse<AdjustmentLog[]>>(`/tasks/${taskId}/adjustments`);
    return response.data;
  },

  getEnergyProfile: async (taskId: string) => {
    const response = await api.get<APIResponse<EnergyProfilePoint[]>>(`/tasks/${taskId}/energy-profile`);
    return response.data;
  },

  getMutationRecommendations: async (taskId: string) => {
    const response = await api.get<APIResponse<MutationRecommendation[]>>(`/tasks/${taskId}/mutations`);
    return response.data;
  },

  generateMutations: async (taskId: string) => {
    const response = await api.post<APIResponse<MutationRecommendation[]>>(`/tasks/${taskId}/generate-mutations`);
    return response.data;
  },

  exportTasks: async (params: {
    enzyme_ec?: string;
    reaction_type?: string;
    start_date?: string;
    end_date?: string;
    export_format?: 'json' | 'csv';
  }) => {
    const token = localStorage.getItem('access_token');
    const queryParams = new URLSearchParams();
    if (params.enzyme_ec) queryParams.append('enzyme_ec', params.enzyme_ec);
    if (params.reaction_type) queryParams.append('reaction_type', params.reaction_type);
    if (params.start_date) queryParams.append('start_date', params.start_date);
    if (params.end_date) queryParams.append('end_date', params.end_date);
    if (params.export_format) queryParams.append('export_format', params.export_format);
    
    const url = `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'}/tasks/export/data?${queryParams.toString()}`;
    
    const response = await fetch(url, {
      headers: {
        'Authorization': `Bearer ${token}`,
      },
    });
    
    if (!response.ok) {
      throw new Error('导出失败');
    }
    
    const blob = await response.blob();
    const blobUrl = URL.createObjectURL(blob);
    const timestamp = new Date().toISOString().slice(0, 10);
    const a = document.createElement('a');
    a.href = blobUrl;
    a.download = `qmmm_export_${timestamp}.${params.export_format}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(blobUrl);
  },
};

export const fileAPI = {
  upload: async (file: File, onProgress?: (progress: number) => void) => {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await api.post<APIResponse<{ id: string; filename: string }>>('/files/upload', formData, {
      onUploadProgress: (progressEvent) => {
        if (progressEvent.total && onProgress) {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          onProgress(percentCompleted);
        }
      },
    });
    return response.data;
  },

  getFile: async (fileId: string) => {
    const response = await api.get(`/files/${fileId}`);
    return response.data;
  },

  downloadFile: async (fileId: string) => {
    window.open(`/api/v1/files/${fileId}/download`, '_blank');
  },

  deleteFile: async (fileId: string) => {
    const response = await api.delete<APIResponse<boolean>>(`/files/${fileId}`);
    return response.data;
  },
};

export const approvalAPI = {
  getPendingApprovals: async (page = 1, pageSize = 20, approvalLevel?: number) => {
    const params = new URLSearchParams();
    params.append('page', page.toString());
    params.append('page_size', pageSize.toString());
    if (approvalLevel) params.append('approval_level', approvalLevel.toString());
    
    const response = await api.get<APIResponse<PaginatedResponse<Task>>>(`/approvals/pending?${params.toString()}`);
    return response.data;
  },

  getApprovalHistory: async (taskId: string) => {
    const response = await api.get<APIResponse<any[]>>(`/approvals/${taskId}/history`);
    return response.data;
  },

  approveTask: async (taskId: string, comments?: string, checks?: Record<string, boolean>) => {
    const response = await api.post<APIResponse<Task>>(`/approvals/${taskId}/approve`, {
      comments,
      checks,
    });
    return response.data;
  },

  rejectTask: async (taskId: string, comments: string, checks?: Record<string, boolean>) => {
    const response = await api.post<APIResponse<Task>>(`/approvals/${taskId}/reject`, {
      comments,
      checks,
    });
    return response.data;
  },

  resubmitTask: async (taskId: string) => {
    const response = await api.post<APIResponse<Task>>(`/approvals/${taskId}/resubmit`);
    return response.data;
  },

  getPublishedResults: async (page = 1, pageSize = 20, enzymeEc?: string, reactionType?: string) => {
    const params = new URLSearchParams();
    params.append('page', page.toString());
    params.append('page_size', pageSize.toString());
    if (enzymeEc) params.append('enzyme_ec', enzymeEc);
    if (reactionType) params.append('reaction_type', reactionType);
    
    const response = await api.get<APIResponse<PaginatedResponse<Task>>>(`/approvals/published?${params.toString()}`);
    return response.data;
  },
};

export const statsAPI = {
  getDashboardStats: async () => {
    const response = await api.get<APIResponse<DashboardStats>>('/stats/dashboard');
    return response.data;
  },

  getDailyStats: async (days = 30) => {
    const response = await api.get<APIResponse<any[]>>(`/stats/daily?days=${days}`);
    return response.data;
  },

  getGroupRanking: async (limit = 10) => {
    const response = await api.get<APIResponse<any[]>>(`/stats/groups/ranking?limit=${limit}`);
    return response.data;
  },

  getAdjustmentStats: async () => {
    const response = await api.get<APIResponse<any>>('/stats/adjustments');
    return response.data;
  },

  getReactionTypeStats: async () => {
    const response = await api.get<APIResponse<any[]>>('/stats/reaction-types');
    return response.data;
  },

  getApprovalStats: async () => {
    const response = await api.get<APIResponse<any>>('/stats/approvals');
    return response.data;
  },
};

export default api;
