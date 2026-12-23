import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { 
  FileImage, 
  Play, 
  CheckCircle, 
  AlertCircle, 
  Loader2, 
  Trash2,
  Eye,
  EyeOff
} from 'lucide-react';
import { MediaFile, DetectionResult, DetectionTriggerResponse, ProcessingStatus } from '@/types/media';
import { mediaService } from '@/services/media.service';
import { ImageViewer } from './ImageViewer';
import { DetectionList } from './DetectionList';

interface MediaFileCardProps {
  mediaFile: MediaFile;
  onDetectionComplete: (result: DetectionTriggerResponse) => void;
  onDelete: (mediaFileId: number) => void;
}

export function MediaFileCard({ mediaFile, onDetectionComplete, onDelete }: MediaFileCardProps) {
  const [isDetecting, setIsDetecting] = useState(false);
  const [detectionResult, setDetectionResult] = useState<DetectionResult | null>(null);
  const [showAnnotations, setShowAnnotations] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isLoadingResults, setIsLoadingResults] = useState(false);

  const handleDetect = async () => {
    setError(null);
    setIsDetecting(true);

    try {
      const triggerResult = await mediaService.triggerDetection(mediaFile.id);
      onDetectionComplete(triggerResult);
      
      // Now load full detection results to show bounding boxes
      const fullResults = await mediaService.getDetectionResults(mediaFile.id);
      setDetectionResult(fullResults);
      setShowAnnotations(true);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to run detection');
    } finally {
      setIsDetecting(false);
    }
  };

  const handleLoadResults = async () => {
    setIsLoadingResults(true);
    try {
      const result = await mediaService.getDetectionResults(mediaFile.id);
      setDetectionResult(result);
      setShowAnnotations(true);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'No detection results found');
    } finally {
      setIsLoadingResults(false);
    }
  };

  const handleDelete = async () => {
    if (!confirm('Are you sure you want to delete this media file? This action cannot be undone.')) {
      return;
    }

    try {
      await mediaService.deleteMedia(mediaFile.id);
      onDelete(mediaFile.id);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to delete media file');
    }
  };

  const getStatusIcon = (status: ProcessingStatus) => {
    switch (status) {
      case ProcessingStatus.COMPLETED:
        return <CheckCircle className="h-4 w-4 text-green-600" />;
      case ProcessingStatus.PROCESSING:
        return <Loader2 className="h-4 w-4 text-blue-600 animate-spin" />;
      case ProcessingStatus.FAILED:
        return <AlertCircle className="h-4 w-4 text-red-600" />;
      default:
        return <FileImage className="h-4 w-4 text-gray-600" />;
    }
  };

  const getStatusLabel = (status: ProcessingStatus) => {
    return status.charAt(0).toUpperCase() + status.slice(1).replace('_', ' ');
  };

  const getStatusColor = (status: ProcessingStatus) => {
    switch (status) {
      case ProcessingStatus.COMPLETED:
        return 'bg-green-100 text-green-800';
      case ProcessingStatus.PROCESSING:
        return 'bg-blue-100 text-blue-800';
      case ProcessingStatus.FAILED:
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-2">
            <FileImage className="h-5 w-5 text-muted-foreground" />
            <div>
              <CardTitle className="text-lg">{mediaFile.file_name}</CardTitle>
              <p className="text-xs text-muted-foreground mt-1">
                {(mediaFile.file_size / 1024 / 1024).toFixed(2)} MB
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className={`px-2 py-1 rounded-full text-xs font-medium flex items-center gap-1 ${getStatusColor(mediaFile.processing_status)}`}>
              {getStatusIcon(mediaFile.processing_status)}
              {getStatusLabel(mediaFile.processing_status)}
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={handleDelete}
              className="text-red-600 hover:text-red-800 hover:bg-red-50"
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Image Viewer */}
        <ImageViewer
          mediaFile={mediaFile}
          detections={showAnnotations ? detectionResult?.detections : undefined}
        />

        {/* Actions */}
        <div className="flex gap-2">
          <Button
            onClick={handleDetect}
            disabled={isDetecting || mediaFile.processing_status === ProcessingStatus.PROCESSING}
            className="flex-1"
          >
            {isDetecting ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Running Detection...
              </>
            ) : (
              <>
                <Play className="h-4 w-4 mr-2" />
                Run AI Detection
              </>
            )}
          </Button>

          {detectionResult && (
            <Button
              variant="outline"
              onClick={() => setShowAnnotations(!showAnnotations)}
            >
              {showAnnotations ? (
                <>
                  <EyeOff className="h-4 w-4 mr-2" />
                  Hide
                </>
              ) : (
                <>
                  <Eye className="h-4 w-4 mr-2" />
                  Show
                </>
              )}
            </Button>
          )}

          {!detectionResult && mediaFile.processing_status === ProcessingStatus.COMPLETED && (
            <Button
              variant="outline"
              onClick={handleLoadResults}
              disabled={isLoadingResults}
            >
              {isLoadingResults ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                'Load Results'
              )}
            </Button>
          )}
        </div>

        {/* Error Display */}
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-2">
            <AlertCircle className="h-5 w-5 text-red-600 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}

        {/* Detection Results */}
        {detectionResult && showAnnotations && (
          <DetectionList detectionResult={detectionResult} />
        )}
      </CardContent>
    </Card>
  );
}
