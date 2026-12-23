import { apiClient } from './api';
import { DashboardStats, RecentInspection, CriticalViolation } from '@/types';

export const dashboardService = {
  async getStats(): Promise<DashboardStats> {
    const response = await apiClient.get<DashboardStats>('/dashboard/stats');
    return response.data;
  },

  async getRecentInspections(limit: number = 5): Promise<RecentInspection[]> {
    const response = await apiClient.get<RecentInspection[]>('/dashboard/recent-inspections', {
      params: { limit },
    });
    return response.data;
  },

  async getCriticalViolations(limit: number = 5): Promise<CriticalViolation[]> {
    const response = await apiClient.get<CriticalViolation[]>('/dashboard/critical-violations', {
      params: { limit },
    });
    return response.data;
  },
};
