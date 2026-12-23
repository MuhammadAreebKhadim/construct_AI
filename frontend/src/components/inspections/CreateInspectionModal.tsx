import { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { inspectionService } from '@/services/inspection.service';
import { siteService } from '@/services/site.service';
import { InspectionCreate, InspectionStatus, ConstructionSite } from '@/types';
import { X } from 'lucide-react';

interface CreateInspectionModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export function CreateInspectionModal({ open, onClose, onSuccess }: CreateInspectionModalProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [sites, setSites] = useState<ConstructionSite[]>([]);
  const [formData, setFormData] = useState<InspectionCreate>({
    site_id: 0,
    title: '',
    description: '',
    inspection_date: new Date().toISOString().split('T')[0],
    status: InspectionStatus.DRAFT,
  });

  useEffect(() => {
    if (open) {
      loadSites();
    }
  }, [open]);

  const loadSites = async () => {
    try {
      const response = await siteService.getAllSites({ limit: 100 });
      setSites(response.sites);
      if (response.sites.length > 0) {
        setFormData(prev => ({ ...prev, site_id: response.sites[0].id }));
      }
    } catch (error) {
      console.error('Failed to load sites:', error);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      await inspectionService.createInspection(formData);
      setFormData({
        site_id: sites[0]?.id || 0,
        title: '',
        description: '',
        inspection_date: new Date().toISOString().split('T')[0],
        status: InspectionStatus.DRAFT,
      });
      onSuccess();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to create inspection');
    } finally {
      setLoading(false);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="sticky top-0 bg-white border-b px-6 py-4 flex items-center justify-between">
          <h2 className="text-xl font-semibold">Create Inspection</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-700">
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          {error && (
            <div className="bg-red-50 border border-red-200 text-red-800 px-4 py-3 rounded">
              {error}
            </div>
          )}

          <div className="space-y-2">
            <Label htmlFor="site_id">Construction Site *</Label>
            <select
              id="site_id"
              required
              className="w-full border rounded-md px-3 py-2"
              value={formData.site_id}
              onChange={(e) => setFormData({ ...formData, site_id: parseInt(e.target.value) })}
            >
              <option value="">Select a site...</option>
              {sites.map((site) => (
                <option key={site.id} value={site.id}>
                  {site.name} - {site.location}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="title">Inspection Title *</Label>
            <Input
              id="title"
              required
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
              placeholder="e.g., Monthly Safety Inspection"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="description">Description</Label>
            <textarea
              id="description"
              className="w-full border rounded-md px-3 py-2 min-h-[100px]"
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              placeholder="Enter inspection description..."
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="inspection_date">Inspection Date *</Label>
              <Input
                id="inspection_date"
                type="date"
                required
                value={formData.inspection_date}
                onChange={(e) => setFormData({ ...formData, inspection_date: e.target.value })}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="status">Status</Label>
              <select
                id="status"
                className="w-full border rounded-md px-3 py-2"
                value={formData.status}
                onChange={(e) => setFormData({ ...formData, status: e.target.value as InspectionStatus })}
              >
                <option value="draft">Draft</option>
                <option value="scheduled">Scheduled</option>
                <option value="in_progress">In Progress</option>
              </select>
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-4">
            <Button type="button" variant="outline" onClick={onClose} disabled={loading}>
              Cancel
            </Button>
            <Button type="submit" disabled={loading}>
              {loading ? 'Creating...' : 'Create Inspection'}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
