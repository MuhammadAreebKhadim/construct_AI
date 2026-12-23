import { useState, useEffect } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Building2, ClipboardCheck, AlertTriangle, TrendingUp } from 'lucide-react';
import { dashboardService } from '@/services/dashboard.service';
import { DashboardStats, RecentInspection, CriticalViolation } from '@/types';
import { format } from 'date-fns';
import { useNavigate } from 'react-router-dom';

export function Dashboard() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentInspections, setRecentInspections] = useState<RecentInspection[]>([]);
  const [criticalViolations, setCriticalViolations] = useState<CriticalViolation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      const [statsData, inspections, violations] = await Promise.all([
        dashboardService.getStats(),
        dashboardService.getRecentInspections(5),
        dashboardService.getCriticalViolations(5),
      ]);
      setStats(statsData);
      setRecentInspections(inspections);
      setCriticalViolations(violations);
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const statCards = [
    {
      title: 'Active Sites',
      value: stats?.active_sites || 0,
      total: stats?.total_sites || 0,
      icon: Building2,
      description: 'Construction sites',
      color: 'text-blue-600',
      bgColor: 'bg-blue-50',
    },
    {
      title: 'Inspections',
      value: stats?.total_inspections || 0,
      pending: stats?.pending_inspections || 0,
      icon: ClipboardCheck,
      description: 'Total inspections',
      color: 'text-green-600',
      bgColor: 'bg-green-50',
    },
    {
      title: 'Violations',
      value: stats?.total_violations || 0,
      critical: stats?.critical_violations || 0,
      icon: AlertTriangle,
      description: 'Pending review',
      color: 'text-red-600',
      bgColor: 'bg-red-50',
    },
    {
      title: 'Compliance',
      value: `${stats?.compliance_rate || 0}%`,
      icon: TrendingUp,
      description: 'Overall rate',
      color: 'text-purple-600',
      bgColor: 'bg-purple-50',
    },
  ];

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto"></div>
          <p className="mt-4 text-muted-foreground">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Welcome Section */}
      <div>
        <h2 className="text-3xl font-bold tracking-tight text-gray-900">
          Welcome back, {user?.full_name}
        </h2>
        <p className="text-muted-foreground mt-2">
          Here's an overview of your construction site safety management.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {statCards.map((stat) => (
          <Card key={stat.title}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">
                {stat.title}
              </CardTitle>
              <div className={`p-2 rounded-lg ${stat.bgColor}`}>
                <stat.icon className={`h-4 w-4 ${stat.color}`} />
              </div>
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stat.value}</div>
              <p className="text-xs text-muted-foreground mt-1">
                {stat.description}
              </p>
              {'pending' in stat && stat.pending !== undefined && stat.pending > 0 && (
                <p className="text-xs text-orange-600 mt-1">
                  {stat.pending} pending
                </p>
              )}
              {'critical' in stat && stat.critical !== undefined && stat.critical > 0 && (
                <p className="text-xs text-red-600 mt-1">
                  {stat.critical} critical
                </p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Recent Activity */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent Inspections</CardTitle>
          </CardHeader>
          <CardContent>
            {recentInspections.length === 0 ? (
              <div className="text-sm text-muted-foreground text-center py-8">
                No inspections yet. Create your first site and inspection to get started.
              </div>
            ) : (
              <div className="space-y-3">
                {recentInspections.map((inspection) => (
                  <div
                    key={inspection.id}
                    className="flex items-start justify-between p-3 hover:bg-gray-50 rounded-lg cursor-pointer"
                    onClick={() => navigate(`/inspections/${inspection.id}`)}
                  >
                    <div className="flex-1">
                      <p className="font-medium text-sm">{inspection.title}</p>
                      <p className="text-xs text-muted-foreground">{inspection.site_name}</p>
                      <p className="text-xs text-muted-foreground mt-1">
                        {format(new Date(inspection.inspection_date), 'MMM dd, yyyy')}
                      </p>
                    </div>
                    <span className="text-xs px-2 py-1 rounded-full bg-blue-100 text-blue-800">
                      {inspection.status.replace('_', ' ')}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Critical Violations</CardTitle>
          </CardHeader>
          <CardContent>
            {criticalViolations.length === 0 ? (
              <div className="text-sm text-muted-foreground text-center py-8">
                No critical violations detected yet.
              </div>
            ) : (
              <div className="space-y-3">
                {criticalViolations.map((violation) => (
                  <div
                    key={violation.id}
                    className="p-3 hover:bg-gray-50 rounded-lg cursor-pointer border-l-4 border-red-500"
                    onClick={() => navigate(`/violations/${violation.id}`)}
                  >
                    <p className="font-medium text-sm">{violation.description}</p>
                    <p className="text-xs text-muted-foreground">{violation.site_name}</p>
                    <p className="text-xs text-red-600 mt-1">
                      {format(new Date(violation.created_at), 'MMM dd, yyyy')}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Getting Started */}
      {stats && stats.total_sites === 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Getting Started</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-start gap-4">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-white text-sm font-semibold">
                  1
                </div>
                <div>
                  <h4 className="font-semibold">Create Construction Sites</h4>
                  <p className="text-sm text-muted-foreground">
                    Add your construction sites to start monitoring safety.
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-4">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-white text-sm font-semibold">
                  2
                </div>
                <div>
                  <h4 className="font-semibold">Create Inspections</h4>
                  <p className="text-sm text-muted-foreground">
                    Schedule and conduct safety inspections for your sites.
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-4">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-white text-sm font-semibold">
                  3
                </div>
                <div>
                  <h4 className="font-semibold">Upload Media</h4>
                  <p className="text-sm text-muted-foreground">
                    Upload images for AI-powered safety analysis (Coming in Milestone 3).
                  </p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
