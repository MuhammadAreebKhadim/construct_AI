import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { InspectionSummary as InspectionSummaryType } from '@/types/media';
import { 
  FileImage, 
  Shield, 
  AlertTriangle, 
  CheckCircle, 
  XCircle,
  TrendingUp,
  Clock
} from 'lucide-react';

interface InspectionSummaryProps {
  summary: InspectionSummaryType;
}

export function InspectionSummary({ summary }: InspectionSummaryProps) {
  const compliancePercentage = summary.compliance_rate * 100;

  const getComplianceColor = (rate: number) => {
    if (rate >= 90) return 'text-green-600';
    if (rate >= 70) return 'text-yellow-600';
    return 'text-red-600';
  };

  return (
    <div className="space-y-4">
      {/* Compliance Rate Card */}
      <Card className="bg-gradient-to-br from-blue-50 to-blue-100 border-blue-200">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-blue-900">
            <TrendingUp className="h-5 w-5" />
            Overall Compliance Rate
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-end gap-2">
            <span className={`text-5xl font-bold ${getComplianceColor(compliancePercentage)}`}>
              {compliancePercentage.toFixed(1)}%
            </span>
            <span className="text-sm text-muted-foreground mb-2">
              of inspected areas compliant
            </span>
          </div>
        </CardContent>
      </Card>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {/* Media Files */}
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-blue-100 rounded-lg">
                <FileImage className="h-5 w-5 text-blue-600" />
              </div>
              <div>
                <p className="text-2xl font-bold">{summary.total_media_files}</p>
                <p className="text-xs text-muted-foreground">Total Images</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Processed */}
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-green-100 rounded-lg">
                <CheckCircle className="h-5 w-5 text-green-600" />
              </div>
              <div>
                <p className="text-2xl font-bold">{summary.processed_files}</p>
                <p className="text-xs text-muted-foreground">Processed</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Pending */}
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-yellow-100 rounded-lg">
                <Clock className="h-5 w-5 text-yellow-600" />
              </div>
              <div>
                <p className="text-2xl font-bold">{summary.pending_files}</p>
                <p className="text-xs text-muted-foreground">Pending</p>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Failed */}
        <Card>
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-red-100 rounded-lg">
                <XCircle className="h-5 w-5 text-red-600" />
              </div>
              <div>
                <p className="text-2xl font-bold">{summary.failed_files}</p>
                <p className="text-xs text-muted-foreground">Failed</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Violations Summary */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield className="h-5 w-5" />
            Violations Summary
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <p className="text-3xl font-bold text-gray-900">{summary.total_violations}</p>
              <p className="text-xs text-muted-foreground mt-1">Total Violations</p>
            </div>

            <div className="text-center p-4 bg-blue-50 rounded-lg">
              <p className="text-3xl font-bold text-blue-900">{summary.pending_violations}</p>
              <p className="text-xs text-blue-700 mt-1">Pending Review</p>
            </div>

            <div className="text-center p-4 bg-green-50 rounded-lg">
              <p className="text-3xl font-bold text-green-900">{summary.confirmed_violations}</p>
              <p className="text-xs text-green-700 mt-1">Confirmed</p>
            </div>

            <div className="text-center p-4 bg-red-50 rounded-lg">
              <p className="text-3xl font-bold text-red-900">{summary.critical_violations}</p>
              <p className="text-xs text-red-700 mt-1">Critical</p>
            </div>
          </div>

          {summary.pending_violations > 0 && (
            <div className="mt-4 p-3 bg-yellow-50 border border-yellow-200 rounded-lg flex items-start gap-2">
              <AlertTriangle className="h-5 w-5 text-yellow-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-medium text-yellow-800">
                  {summary.pending_violations} violation{summary.pending_violations !== 1 ? 's' : ''} pending review
                </p>
                <p className="text-xs text-yellow-700 mt-1">
                  Review these violations to ensure construction site safety compliance.
                </p>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Detections Stats */}
      <Card>
        <CardHeader>
          <CardTitle>Detection Statistics</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm text-muted-foreground">Total Detections</span>
              <span className="text-lg font-semibold">{summary.total_detections}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-muted-foreground">Average per Image</span>
              <span className="text-lg font-semibold">
                {summary.processed_files > 0
                  ? (summary.total_detections / summary.processed_files).toFixed(1)
                  : '0'}
              </span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
