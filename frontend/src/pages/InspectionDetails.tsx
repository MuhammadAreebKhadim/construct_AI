import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { 
  ClipboardCheck, 
  Building2, 
  Calendar, 
  User, 
  ArrowLeft, 
  Edit, 
  Trash2,
  Upload,
  FileImage,
  AlertTriangle,
  BarChart3,
  CheckCircle,
  Loader2
} from 'lucide-react';
import { inspectionService } from '@/services/inspection.service';
import { siteService } from '@/services/site.service';
import { mediaService } from '@/services/media.service';
import { Inspection, ConstructionSite, InspectionStatus } from '@/types';
import { 
  MediaFile, 
  DetectionResult,
  DetectionTriggerResponse,
  InspectionSummary as InspectionSummaryType,
  SafetyViolationSummary 
} from '@/types/media';
import { format } from 'date-fns';
import { MediaUploadSection } from '@/components/inspection/MediaUploadSection';
import { MediaFileCard } from '@/components/inspection/MediaFileCard';
import { ViolationReviewCard } from '@/components/inspection/ViolationReviewCard';
import { InspectionSummary } from '@/components/inspection/InspectionSummary';

export function InspectionDetails() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [site, setSite] = useState<ConstructionSite | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (id) {
      loadInspectionDetails();
    }
  }, [id]);

  const loadInspectionDetails = async () => {
    try {
      setLoading(true);
      const inspectionData = await inspectionService.getInspection(parseInt(id!));
      setInspection(inspectionData);

      // Load site details
      const siteData = await siteService.getSite(inspectionData.site_id);
      setSite(siteData);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load inspection details');
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    const colors: any = {
      draft: 'bg-gray-100 text-gray-800',
      scheduled: 'bg-blue-100 text-blue-800',
      in_progress: 'bg-yellow-100 text-yellow-800',
      completed: 'bg-green-100 text-green-800',
      cancelled: 'bg-red-100 text-red-800',
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  const getStatusLabel = (status: string) => {
    return status.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  const handleDelete = async () => {
    if (!inspection) return;

    const confirmed = window.confirm(
      `Are you sure you want to delete this inspection? This action cannot be undone.`
    );

    if (confirmed) {
      try {
        await inspectionService.deleteInspection(inspection.id);
        navigate('/inspections');
      } catch (err: any) {
        alert(err.response?.data?.detail || 'Failed to delete inspection. It may have related data.');
      }
    }
  };

  const handleStatusChange = async (newStatus: InspectionStatus) => {
    if (!inspection) return;

    try {
      const updated = await inspectionService.updateInspectionStatus(inspection.id, newStatus);
      setInspection(updated);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to update status');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
          <p className="mt-4 text-muted-foreground">Loading inspection details...</p>
        </div>
      </div>
    );
  }

  if (error || !inspection) {
    return (
      <div className="space-y-6">
        <Button variant="outline" onClick={() => navigate('/inspections')}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Inspections
        </Button>
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-red-600">{error || 'Inspection not found'}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Button variant="outline" onClick={() => navigate('/inspections')}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
          <div>
            <h2 className="text-3xl font-bold tracking-tight">{inspection.title}</h2>
            <p className="text-muted-foreground">
              Inspection #{inspection.id}
            </p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => navigate(`/inspections/${inspection.id}/edit`)}>
            <Edit className="h-4 w-4 mr-2" />
            Edit
          </Button>
          <Button variant="destructive" onClick={handleDelete}>
            <Trash2 className="h-4 w-4 mr-2" />
            Delete
          </Button>
        </div>
      </div>

      {/* Main Content */}
      <div className="grid gap-6 md:grid-cols-3">
        {/* Inspection Details */}
        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle>Inspection Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-start gap-3">
              <ClipboardCheck className="h-5 w-5 text-muted-foreground mt-0.5" />
              <div>
                <p className="text-sm font-medium">Title</p>
                <p className="text-sm text-muted-foreground">{inspection.title}</p>
              </div>
            </div>

            {inspection.description && (
              <div>
                <p className="text-sm font-medium mb-1">Description</p>
                <p className="text-sm text-muted-foreground">{inspection.description}</p>
              </div>
            )}

            <div className="flex items-start gap-3">
              <Calendar className="h-5 w-5 text-muted-foreground mt-0.5" />
              <div>
                <p className="text-sm font-medium">Inspection Date</p>
                <p className="text-sm text-muted-foreground">
                  {format(new Date(inspection.inspection_date), 'MMMM dd, yyyy')}
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Building2 className="h-5 w-5 text-muted-foreground mt-0.5" />
              <div>
                <p className="text-sm font-medium">Construction Site</p>
                {site ? (
                  <div>
                    <p className="text-sm text-muted-foreground">{site.name}</p>
                    <p className="text-xs text-muted-foreground">{site.location}</p>
                    <Button
                      variant="link"
                      className="p-0 h-auto text-xs"
                      onClick={() => navigate(`/sites/${site.id}`)}
                    >
                      View Site Details →
                    </Button>
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">Site ID: {inspection.site_id}</p>
                )}
              </div>
            </div>

            <div className="flex items-start gap-3">
              <User className="h-5 w-5 text-muted-foreground mt-0.5" />
              <div>
                <p className="text-sm font-medium">Inspector</p>
                <p className="text-sm text-muted-foreground">Inspector ID: {inspection.inspector_id}</p>
              </div>
            </div>

            <div>
              <p className="text-sm font-medium mb-1">Created</p>
              <p className="text-sm text-muted-foreground">
                {format(new Date(inspection.created_at), 'MMM dd, yyyy HH:mm')}
              </p>
            </div>

            {inspection.updated_at !== inspection.created_at && (
              <div>
                <p className="text-sm font-medium mb-1">Last Updated</p>
                <p className="text-sm text-muted-foreground">
                  {format(new Date(inspection.updated_at), 'MMM dd, yyyy HH:mm')}
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Status & Actions */}
        <Card>
          <CardHeader>
            <CardTitle>Status</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <p className="text-sm font-medium mb-2">Current Status</p>
              <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(inspection.status)}`}>
                {getStatusLabel(inspection.status)}
              </span>
            </div>

            <div>
              <p className="text-sm font-medium mb-2">Change Status</p>
              <div className="space-y-2">
                <Button
                  size="sm"
                  variant="outline"
                  className="w-full justify-start"
                  onClick={() => handleStatusChange('scheduled' as InspectionStatus)}
                  disabled={inspection.status === 'scheduled'}
                >
                  Scheduled
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  className="w-full justify-start"
                  onClick={() => handleStatusChange('in_progress' as InspectionStatus)}
                  disabled={inspection.status === 'in_progress'}
                >
                  In Progress
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  className="w-full justify-start"
                  onClick={() => handleStatusChange('completed' as InspectionStatus)}
                  disabled={inspection.status === 'completed'}
                >
                  Completed
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  className="w-full justify-start"
                  onClick={() => handleStatusChange('cancelled' as InspectionStatus)}
                  disabled={inspection.status === 'cancelled'}
                >
                  Cancelled
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Media & Findings - Milestone 3 AI Detection */}
      <MediaDetectionSection inspectionId={inspection.id} />
    </div>
  );
}

// Media Detection Section Component
function MediaDetectionSection({ inspectionId }: { inspectionId: number }) {
  const [mediaFiles, setMediaFiles] = useState<MediaFile[]>([]);
  const [summary, setSummary] = useState<InspectionSummaryType | null>(null);
  const [violations, setViolations] = useState<SafetyViolationSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'upload' | 'detections' | 'violations' | 'summary'>('upload');

  useEffect(() => {
    loadInspectionMedia();
  }, [inspectionId]);

  const loadInspectionMedia = async () => {
    try {
      setLoading(true);
      // Load all media files for this inspection
      const mediaData = await mediaService.getInspectionMedia(inspectionId);
      setMediaFiles(mediaData);
      
      // Load summary
      const summaryData = await mediaService.getInspectionSummary(inspectionId);
      setSummary(summaryData);
      
      // Extract violations from summary if available
      if (summaryData.detection_results) {
        const allViolations = summaryData.detection_results.flatMap(
          result => result.violations
        );
        setViolations(allViolations);
      }
    } catch (err: any) {
      console.error('Failed to load inspection media:', err);
      // Don't throw error - allow page to render even if summary fails
    } finally {
      setLoading(false);
    }
  };

  const handleUploadSuccess = (mediaFile: MediaFile) => {
    setMediaFiles(prev => [mediaFile, ...prev]);
    // Automatically switch to detections tab to show uploaded image
    setActiveTab('detections');
    loadInspectionMedia(); // Refresh summary
  };

  const handleDetectionComplete = (result: DetectionTriggerResponse) => {
    // result is DetectionTriggerResponse with just counts
    // Reload inspection media to get full updated data
    loadInspectionMedia();
  };

  const handleMediaDelete = (mediaFileId: number) => {
    setMediaFiles(prev => prev.filter(m => m.id !== mediaFileId));
    loadInspectionMedia(); // Refresh summary
  };

  const handleReviewComplete = () => {
    loadInspectionMedia(); // Refresh summary and violations
  };

  const tabs = [
    { id: 'upload' as const, label: 'Upload', icon: Upload },
    { id: 'detections' as const, label: 'Detections', icon: FileImage, count: mediaFiles.length },
    { id: 'violations' as const, label: 'Violations', icon: AlertTriangle, count: summary?.pending_violations },
    { id: 'summary' as const, label: 'Summary', icon: BarChart3 },
  ];

  return (
    <div className="space-y-4">
      {/* Tabs */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-2 border-b">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`
                  flex items-center gap-2 px-4 py-2 border-b-2 transition-colors
                  ${activeTab === tab.id 
                    ? 'border-primary text-primary font-medium' 
                    : 'border-transparent text-muted-foreground hover:text-foreground'}
                `}
              >
                <tab.icon className="h-4 w-4" />
                {tab.label}
                {tab.count !== undefined && tab.count > 0 && (
                  <span className="ml-1 px-2 py-0.5 bg-primary/10 text-primary rounded-full text-xs font-medium">
                    {tab.count}
                  </span>
                )}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Tab Content */}
      {activeTab === 'upload' && (
        <MediaUploadSection 
          inspectionId={inspectionId} 
          onUploadSuccess={handleUploadSuccess} 
        />
      )}

      {activeTab === 'detections' && (
        <div className="space-y-4">
          {mediaFiles.length === 0 ? (
            <Card>
              <CardContent className="py-12 text-center">
                <FileImage className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                <p className="text-muted-foreground">
                  No images uploaded yet. Upload images in the Upload tab to run AI detection.
                </p>
              </CardContent>
            </Card>
          ) : (
            mediaFiles.map(mediaFile => (
              <MediaFileCard
                key={mediaFile.id}
                mediaFile={mediaFile}
                onDetectionComplete={handleDetectionComplete}
                onDelete={handleMediaDelete}
              />
            ))
          )}
        </div>
      )}

      {activeTab === 'violations' && (
        <div className="space-y-4">
          {violations.length === 0 && summary?.total_violations === 0 ? (
            <Card>
              <CardContent className="py-12 text-center">
                <CheckCircle className="h-12 w-12 text-green-600 mx-auto mb-4" />
                <p className="text-muted-foreground">
                  No violations detected. All workers are compliant with PPE requirements.
                </p>
              </CardContent>
            </Card>
          ) : (
            <>
              {summary && summary.pending_violations > 0 && (
                <Card className="bg-yellow-50 border-yellow-200">
                  <CardContent className="pt-6">
                    <div className="flex items-center gap-2 text-yellow-800">
                      <AlertTriangle className="h-5 w-5" />
                      <p className="font-medium">
                        {summary.pending_violations} violation{summary.pending_violations !== 1 ? 's' : ''} require review
                      </p>
                    </div>
                  </CardContent>
                </Card>
              )}
              
              {violations.map(violation => (
                <ViolationReviewCard
                  key={violation.id}
                  violation={violation}
                  onReviewComplete={handleReviewComplete}
                />
              ))}
            </>
          )}
        </div>
      )}

      {activeTab === 'summary' && (
        <>
          {loading ? (
            <Card>
              <CardContent className="py-12 text-center">
                <Loader2 className="h-8 w-8 animate-spin text-primary mx-auto mb-4" />
                <p className="text-muted-foreground">Loading summary...</p>
              </CardContent>
            </Card>
          ) : summary ? (
            <InspectionSummary summary={summary} />
          ) : (
            <Card>
              <CardContent className="py-12 text-center">
                <p className="text-muted-foreground">No data available yet.</p>
              </CardContent>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
