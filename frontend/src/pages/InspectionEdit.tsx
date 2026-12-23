import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { ArrowLeft, Save, Loader2 } from 'lucide-react';
import { inspectionService } from '@/services/inspection.service';
import { siteService } from '@/services/site.service';
import { Inspection, InspectionStatus, Site } from '@/types';
import { Alert, AlertDescription } from '@/components/ui/alert';

export function InspectionEdit() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [sites, setSites] = useState<Site[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const [formData, setFormData] = useState({
    site_id: '',
    title: '',
    inspection_date: '',
    status: InspectionStatus.SCHEDULED,
    description: '',
  });

  useEffect(() => {
    loadData();
  }, [id]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [inspectionData, sitesData] = await Promise.all([
        inspectionService.getInspectionById(Number(id)),
        siteService.getSites({})
      ]);
      
      setInspection(inspectionData);
      setSites(sitesData);
      
      // Populate form
      setFormData({
        site_id: inspectionData.site_id.toString(),
        title: inspectionData.title || '',
        inspection_date: inspectionData.inspection_date.split('T')[0],
        status: inspectionData.status,
        description: inspectionData.description || '',
      });
    } catch (err) {
      console.error('Failed to load inspection:', err);
      setError('Failed to load inspection data');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    try {
      setSaving(true);
      setError(null);
      
      await inspectionService.updateInspection(Number(id), {
        site_id: Number(formData.site_id),
        title: formData.title,
        inspection_date: formData.inspection_date,
        status: formData.status,
        description: formData.description || undefined,
      });
      
      navigate(`/inspections/${id}`);
    } catch (err) {
      console.error('Failed to update inspection:', err);
      setError('Failed to update inspection. Please try again.');
      setSaving(false);
    }
  };

  const handleChange = (field: string, value: string) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!inspection) {
    return (
      <div className="container mx-auto p-6">
        <Alert variant="destructive">
          <AlertDescription>Inspection not found</AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6 max-w-4xl">
      <div className="mb-6">
        <Button
          variant="ghost"
          onClick={() => navigate(`/inspections/${id}`)}
          className="mb-4"
        >
          <ArrowLeft className="mr-2 h-4 w-4" />
          Back to Inspection
        </Button>
        
        <div>
          <h1 className="text-3xl font-bold">Edit Inspection</h1>
          <p className="text-muted-foreground mt-1">
            Update inspection details and schedule
          </p>
        </div>
      </div>

      {error && (
        <Alert variant="destructive" className="mb-6">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      <form onSubmit={handleSubmit}>
        <Card>
          <CardHeader>
            <CardTitle>Inspection Information</CardTitle>
            <CardDescription>
              Modify the inspection details below
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <Label htmlFor="site_id">Construction Site *</Label>
                <Select
                  value={formData.site_id}
                  onValueChange={(value) => handleChange('site_id', value)}
                >
                  <SelectTrigger>
                    <SelectValue placeholder="Select site" />
                  </SelectTrigger>
                  <SelectContent>
                    {sites.map((site) => (
                      <SelectItem key={site.id} value={site.id.toString()}>
                        {site.name} - {site.city}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="status">Status *</Label>
                <Select
                  value={formData.status}
                  onValueChange={(value) => handleChange('status', value)}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value={InspectionStatus.SCHEDULED}>
                      Scheduled
                    </SelectItem>
                    <SelectItem value={InspectionStatus.IN_PROGRESS}>
                      In Progress
                    </SelectItem>
                    <SelectItem value={InspectionStatus.COMPLETED}>
                      Completed
                    </SelectItem>
                    <SelectItem value={InspectionStatus.CANCELLED}>
                      Cancelled
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="title">Title *</Label>
                <Input
                  id="title"
                  value={formData.title}
                  onChange={(e) => handleChange('title', e.target.value)}
                  placeholder="e.g., Monthly Safety Inspection"
                  required
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="inspection_date">Inspection Date *</Label>
                <Input
                  id="inspection_date"
                  type="date"
                  value={formData.inspection_date}
                  onChange={(e) => handleChange('inspection_date', e.target.value)}
                  required
                />
              </div>

              <div className="space-y-2 md:col-span-2">
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  value={formData.description}
                  onChange={(e) => handleChange('description', e.target.value)}
                  placeholder="Enter inspection details, scope, and special considerations..."
                  rows={4}
                />
              </div>
            </div>

            <div className="flex justify-end gap-3 pt-4 border-t">
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate(`/inspections/${id}`)}
                disabled={saving}
              >
                Cancel
              </Button>
              <Button type="submit" disabled={saving}>
                {saving ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <Save className="mr-2 h-4 w-4" />
                    Save Changes
                  </>
                )}
              </Button>
            </div>
          </CardContent>
        </Card>
      </form>
    </div>
  );
}
