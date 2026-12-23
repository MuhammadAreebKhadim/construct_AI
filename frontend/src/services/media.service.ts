import { apiClient } from './api';
import {
  MediaFile,
  DetectionResult,
  ViolationReviewRequest,
  InspectionSummary,
} from '@/types/media';

class MediaService {
  /**
   * Get all media files for an inspection
   */
  async getInspectionMedia(inspectionId: number): Promise<MediaFile[]> {
    const response = await apiClient.get<MediaFile[]>(
      `/media/inspections/${inspectionId}/media`
    );
    return response.data;
  }

  /**
   * Upload an image file for an inspection
   */
  async uploadMedia(inspectionId: number, file: File): Promise<MediaFile> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post<MediaFile>(
      `/media/upload?inspection_id=${inspectionId}`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );

    return response.data;
  }

  /**
   * Trigger AI detection on a media file
   */
  async triggerDetection(mediaFileId: number): Promise<DetectionTriggerResponse> {
    const response = await apiClient.post<DetectionTriggerResponse>(
      `/media/${mediaFileId}/detect`
    );

    return response.data;
  }

  /**
   * Get detection results for a media file
   */
  async getDetectionResults(mediaFileId: number): Promise<DetectionResult> {
    const response = await apiClient.get<DetectionResult>(
      `/media/${mediaFileId}/results`
    );

    return response.data;
  }

  /**
   * Get inspection summary with all media and violation stats
   */
  async getInspectionSummary(inspectionId: number): Promise<InspectionSummary> {
    const response = await apiClient.get<InspectionSummary>(
      `/media/inspections/${inspectionId}/summary`
    );

    return response.data;
  }

  /**
   * Review a violation (confirm, reject, or mark as false positive)
   */
  async reviewViolation(
    violationId: number,
    reviewData: ViolationReviewRequest
  ): Promise<void> {
    await apiClient.patch(
      `/media/violations/${violationId}/review`,
      reviewData
    );
  }

  /**
   * Delete a media file
   */
  async deleteMedia(mediaFileId: number): Promise<void> {
    await apiClient.delete(`/media/${mediaFileId}`);
  }

  /**
   * Get media file URL for display
   */
  getMediaUrl(mediaFile: MediaFile, type: 'original' | 'processed' = 'original'): string {
    // Backend serves static files at /static/
    // File path in DB is like: inspections/9/originals/filename.jpg
    // So URL should be: http://localhost:8000/static/inspections/9/originals/filename.jpg
    const baseUrl = import.meta.env.VITE_API_URL?.replace('/api/v1', '') || 'http://localhost:8000';
    return `${baseUrl}/static/${mediaFile.file_path}`;
  }
}

export const mediaService = new MediaService();
