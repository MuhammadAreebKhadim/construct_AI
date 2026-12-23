import { apiClient } from './api';
import { ConstructionSite, ConstructionSiteCreate, SiteStatus } from '@/types';

interface SiteListResponse {
  sites: ConstructionSite[];
  total: number;
}

export const siteService = {
  async getAllSites(params?: {
    skip?: number;
    limit?: number;
    status?: SiteStatus;
    search?: string;
    city?: string;
  }): Promise<SiteListResponse> {
    const response = await apiClient.get<SiteListResponse>('/sites', { params });
    return response.data;
  },

  async getSite(id: number): Promise<ConstructionSite> {
    const response = await apiClient.get<ConstructionSite>(`/sites/${id}`);
    return response.data;
  },

  async createSite(data: ConstructionSiteCreate): Promise<ConstructionSite> {
    const response = await apiClient.post<ConstructionSite>('/sites', data);
    return response.data;
  },

  async updateSite(id: number, data: Partial<ConstructionSiteCreate>): Promise<ConstructionSite> {
    const response = await apiClient.put<ConstructionSite>(`/sites/${id}`, data);
    return response.data;
  },

  async updateSiteStatus(id: number, status: SiteStatus): Promise<ConstructionSite> {
    const response = await apiClient.patch<ConstructionSite>(`/sites/${id}/status`, { status });
    return response.data;
  },

  async deleteSite(id: number): Promise<void> {
    await apiClient.delete(`/sites/${id}`);
  },

  async getSiteStatistics(id: number): Promise<{
    total_inspections: number;
    completed_inspections: number;
    pending_inspections: number;
    site_status: string;
  }> {
    const response = await apiClient.get(`/sites/${id}/statistics`);
    return response.data;
  },

  // Alias for convenience
  async getSites(params?: {
    skip?: number;
    limit?: number;
    status?: SiteStatus;
    search?: string;
    city?: string;
  }): Promise<ConstructionSite[]> {
    const response = await this.getAllSites(params);
    return response.sites;
  },
};
