import { apiClient } from './api';
import { Inspection, InspectionCreate, InspectionStatus } from '@/types';

interface InspectionListResponse {
  inspections: Inspection[];
  total: number;
}

export const inspectionService = {
  async getAllInspections(params?: {
    skip?: number;
    limit?: number;
    site_id?: number;
    status?: InspectionStatus;
    search?: string;
  }): Promise<InspectionListResponse> {
    const response = await apiClient.get<InspectionListResponse>('/inspections', { params });
    return response.data;
  },

  async getInspection(id: number): Promise<Inspection> {
    const response = await apiClient.get<Inspection>(`/inspections/${id}`);
    return response.data;
  },

  // Alias for consistency
  async getInspectionById(id: number): Promise<Inspection> {
    return this.getInspection(id);
  },

  async createInspection(data: InspectionCreate): Promise<Inspection> {
    const response = await apiClient.post<Inspection>('/inspections', data);
    return response.data;
  },

  async updateInspection(id: number, data: Partial<InspectionCreate>): Promise<Inspection> {
    const response = await apiClient.put<Inspection>(`/inspections/${id}`, data);
    return response.data;
  },

  async updateInspectionStatus(id: number, status: InspectionStatus): Promise<Inspection> {
    const response = await apiClient.patch<Inspection>(`/inspections/${id}/status`, { status });
    return response.data;
  },

  async deleteInspection(id: number): Promise<void> {
    await apiClient.delete(`/inspections/${id}`);
  },
};
