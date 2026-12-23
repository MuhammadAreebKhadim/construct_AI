import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Building2, MapPin, Calendar, ArrowLeft, Edit, Trash2 } from 'lucide-react';
import { siteService } from '@/services/site.service';
import { inspectionService } from '@/services/inspection.service';
import { ConstructionSite, Inspection } from '@/types';
import { format } from 'date-fns';

export function SiteDetails() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [site, setSite] = useState<ConstructionSite | null>(null);
  const [inspections, setInspections] = useState<Inspection[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (id) {
      loadSiteDetails();
    }
  }, [id]);

  const loadSiteDetails = async () => {
    try {
      setLoading(true);
      const siteId = parseInt(id!);
      
      const [siteData, inspectionsData, statsData] = await Promise.all([
        siteService.getSite(siteId),
        inspectionService.getAllInspections({ site_id: siteId }),
        siteService.getSiteStatistics(siteId),
      ]);

      setSite(siteData);
      setInspections(inspectionsData.inspections);
      setStats(statsData);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load site details');
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    const colors: any = {
      planning: 'bg-gray-100 text-gray-800',
      active: 'bg-green-100 text-green-800',
      on_hold: 'bg-yellow-100 text-yellow-800',
      completed: 'bg-blue-100 text-blue-800',
      archived: 'bg-gray-100 text-gray-600',
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  const getStatusLabel = (status: string) => {
    const labels: any = {
      planning: 'Planning',
      active: 'Active',
      on_hold: 'On Hold',
      completed: 'Completed',
      archived: 'Archived',
    };
    return labels[status] || status;
  };

  const getInspectionStatusColor = (status: string) => {
    const colors: any = {
      draft: 'bg-gray-100 text-gray-800',
      scheduled: 'bg-blue-100 text-blue-800',
      in_progress: 'bg-yellow-100 text-yellow-800',
      completed: 'bg-green-100 text-green-800',
      cancelled: 'bg-red-100 text-red-800',
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  const handleDelete = async () => {
    if (!site) return;
    
    const confirmed = window.confirm(
      `Are you sure you want to delete "${site.name}"? This action cannot be undone.`
    );
    
    if (confirmed) {
      try {
        await siteService.deleteSite(site.id);
        navigate('/sites');
      } catch (err: any) {
        alert(err.response?.data?.detail || 'Failed to delete site. It may have existing inspections.');
      }
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
          <p className="mt-4 text-muted-foreground">Loading site details...</p>
        </div>
      </div>
    );
  }

  if (error || !site) {
    return (
      <div className="space-y-6">
        <Button variant="outline" onClick={() => navigate('/sites')}>
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Sites
        </Button>
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-red-600">{error || 'Site not found'}</p>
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
          <Button variant="outline" onClick={() => navigate('/sites')}>
            <ArrowLeft className="h-4 w-4 mr-2" />
            Back
          </Button>
          <div>
            <h2 className="text-3xl font-bold tracking-tight">{site.name}</h2>
            <p className="text-muted-foreground">{site.location}</p>
          </div>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => navigate(`/sites/${site.id}/edit`)}>
            <Edit className="h-4 w-4 mr-2" />
            Edit
          </Button>
          <Button variant="destructive" onClick={handleDelete}>
            <Trash2 className="h-4 w-4 mr-2" />
            Delete
          </Button>
        </div>
      </div>

      {/* Site Information */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Site Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-start gap-3">
              <Building2 className="h-5 w-5 text-muted-foreground mt-0.5" />
              <div>
                <p className="text-sm font-medium">Name</p>
                <p className="text-sm text-muted-foreground">{site.name}</p>
              </div>
            </div>

            <div className="flex items-start gap-3">
              <MapPin className="h-5 w-5 text-muted-foreground mt-0.5" />
              <div>
                <p className="text-sm font-medium">Location</p>
                <p className="text-sm text-muted-foreground">{site.location}</p>
                {site.city && <p className="text-sm text-muted-foreground">{site.city}</p>}
              </div>
            </div>

            <div className="flex items-start gap-3">
              <Calendar className="h-5 w-5 text-muted-foreground mt-0.5" />
              <div>
                <p className="text-sm font-medium">Timeline</p>
                {site.start_date && (
                  <p className="text-sm text-muted-foreground">
                    Start: {format(new Date(site.start_date), 'MMM dd, yyyy')}
                  </p>
                )}
                {site.expected_completion_date && (
                  <p className="text-sm text-muted-foreground">
                    Expected Completion: {format(new Date(site.expected_completion_date), 'MMM dd, yyyy')}
                  </p>
                )}
                {!site.start_date && !site.expected_completion_date && (
                  <p className="text-sm text-muted-foreground">Not specified</p>
                )}
              </div>
            </div>

            <div>
              <p className="text-sm font-medium mb-2">Status</p>
              <span className={`px-3 py-1 rounded-full text-xs font-medium ${getStatusColor(site.status)}`}>
                {getStatusLabel(site.status)}
              </span>
            </div>

            {site.description && (
              <div>
                <p className="text-sm font-medium mb-1">Description</p>
                <p className="text-sm text-muted-foreground">{site.description}</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Statistics */}
        <Card>
          <CardHeader>
            <CardTitle>Inspection Statistics</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="text-center p-4 bg-blue-50 rounded-lg">
                <p className="text-3xl font-bold text-blue-600">{stats?.total_inspections || 0}</p>
                <p className="text-sm text-muted-foreground">Total</p>
              </div>
              <div className="text-center p-4 bg-green-50 rounded-lg">
                <p className="text-3xl font-bold text-green-600">{stats?.completed_inspections || 0}</p>
                <p className="text-sm text-muted-foreground">Completed</p>
              </div>
              <div className="text-center p-4 bg-yellow-50 rounded-lg">
                <p className="text-3xl font-bold text-yellow-600">{stats?.pending_inspections || 0}</p>
                <p className="text-sm text-muted-foreground">Pending</p>
              </div>
              <div className="text-center p-4 bg-gray-50 rounded-lg">
                <p className="text-xs font-medium text-gray-600">{stats?.site_status || site.status}</p>
                <p className="text-sm text-muted-foreground">Site Status</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Inspections */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Inspections</CardTitle>
            <Button onClick={() => navigate('/inspections')}>
              View All Inspections
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {inspections.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">
              No inspections for this site yet.
            </div>
          ) : (
            <div className="space-y-3">
              {inspections.map((inspection) => (
                <div
                  key={inspection.id}
                  className="flex items-center justify-between p-4 border rounded-lg hover:bg-gray-50 cursor-pointer"
                  onClick={() => navigate(`/inspections/${inspection.id}`)}
                >
                  <div className="flex-1">
                    <h4 className="font-medium">{inspection.title}</h4>
                    {inspection.description && (
                      <p className="text-sm text-muted-foreground">{inspection.description}</p>
                    )}
                    <p className="text-xs text-muted-foreground mt-1">
                      {format(new Date(inspection.inspection_date), 'MMM dd, yyyy')}
                    </p>
                  </div>
                  <span className={`px-3 py-1 rounded-full text-xs font-medium ${getInspectionStatusColor(inspection.status)}`}>
                    {inspection.status.replace('_', ' ')}
                  </span>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
