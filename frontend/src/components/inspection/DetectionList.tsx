import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { DetectionResult } from '@/types/media';
import { AlertTriangle, CheckCircle, Users, HardHat, Shield } from 'lucide-react';

interface DetectionListProps {
  detectionResult: DetectionResult;
}

export function DetectionList({ detectionResult }: DetectionListProps) {
  // Safety check - component might render before detection completes
  if (!detectionResult || !detectionResult.detections) {
    return (
      <Card>
        <CardContent className="py-6 text-center text-muted-foreground">
          <p>No detection results available yet. Run AI detection to see results.</p>
        </CardContent>
      </Card>
    );
  }

  const { detections, ppe_compliance_results = [], violations = [] } = detectionResult;

  // Safety check for detections array
  if (!Array.isArray(detections) || detections.length === 0) {
    return (
      <Card>
        <CardContent className="py-6 text-center text-muted-foreground">
          <p>No objects detected in this image.</p>
        </CardContent>
      </Card>
    );
  }

  // Group detections by class
  const detectionsByClass = detections.reduce((acc, detection) => {
    if (!acc[detection.class_name]) {
      acc[detection.class_name] = [];
    }
    acc[detection.class_name].push(detection);
    return acc;
  }, {} as Record<string, typeof detections>);

  const personCount = detectionsByClass['person']?.length || 0;
  const compliantWorkers = Array.isArray(ppe_compliance_results) ? ppe_compliance_results.filter(c => c.compliance_status === 'compliant').length : 0;
  const nonCompliantWorkers = Array.isArray(ppe_compliance_results) ? ppe_compliance_results.filter(c => c.compliance_status === 'non_compliant').length : 0;
  const uncertainWorkers = Array.isArray(ppe_compliance_results) ? ppe_compliance_results.filter(c => c.compliance_status === 'uncertain').length : 0;

  return (
    <div className="space-y-4">
      {/* AI Detection Disclaimer */}
      <Card className="border-amber-200 bg-amber-50">
        <CardContent className="py-3">
          <div className="flex items-start gap-3">
            <AlertTriangle className="h-5 w-5 text-amber-600 mt-0.5 flex-shrink-0" />
            <div className="text-sm">
              <p className="font-semibold text-amber-900 mb-1">
                AI Detection Limitations
              </p>
              <p className="text-amber-800 mb-2">
                Independent validation shows <strong>43% recall rate</strong>. This system is a 
                <strong> screening tool only</strong> - not suitable for compliance decisions without human review.
              </p>
              <ul className="text-amber-700 space-y-0.5 ml-4 list-disc">
                <li>Misses ~40% of helmets, ~49% of vests</li>
                <li>Cannot reliably detect gloves (0% accuracy)</li>
                <li>Cannot detect safety violations reliably</li>
                <li>All flagged issues marked "UNCERTAIN" require review</li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        <div className="p-3 bg-blue-50 rounded-lg">
          <div className="flex items-center gap-2 text-blue-700 mb-1">
            <Users className="h-4 w-4" />
            <span className="text-xs font-medium">People</span>
          </div>
          <p className="text-2xl font-bold text-blue-900">{personCount}</p>
        </div>

        <div className="p-3 bg-green-50 rounded-lg">
          <div className="flex items-center gap-2 text-green-700 mb-1">
            <CheckCircle className="h-4 w-4" />
            <span className="text-xs font-medium">Compliant</span>
          </div>
          <p className="text-2xl font-bold text-green-900">{compliantWorkers}</p>
        </div>

        <div className="p-3 bg-amber-50 rounded-lg">
          <div className="flex items-center gap-2 text-amber-700 mb-1">
            <AlertTriangle className="h-4 w-4" />
            <span className="text-xs font-medium">Needs Review</span>
          </div>
          <p className="text-2xl font-bold text-amber-900">{uncertainWorkers}</p>
          <p className="text-[10px] text-amber-600 mt-0.5">UNCERTAIN status</p>
        </div>

        <div className="p-3 bg-red-50 rounded-lg">
          <div className="flex items-center gap-2 text-red-700 mb-1">
            <AlertTriangle className="h-4 w-4" />
            <span className="text-xs font-medium">Non-Compliant</span>
          </div>
          <p className="text-2xl font-bold text-red-900">{nonCompliantWorkers}</p>
        </div>

        <div className="p-3 bg-orange-50 rounded-lg">
          <div className="flex items-center gap-2 text-orange-700 mb-1">
            <Shield className="h-4 w-4" />
            <span className="text-xs font-medium">Violations</span>
          </div>
          <p className="text-2xl font-bold text-orange-900">{violations.length}</p>
        </div>
      </div>

      {/* Detections by Class */}
      <Card>
        <CardHeader>
          <CardTitle className="text-sm flex items-center gap-2">
            <HardHat className="h-4 w-4" />
            Detected Objects ({detections.length})
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {Object.entries(detectionsByClass).map(([className, classDetections]) => (
              <div
                key={className}
                className="flex items-center justify-between p-2 bg-gray-50 rounded"
              >
                <span className="text-sm font-medium capitalize">{className.replace('-', ' ')}</span>
                <div className="flex items-center gap-2">
                  <span className="text-sm text-muted-foreground">
                    {classDetections.length} detected
                  </span>
                  <span className="text-xs text-muted-foreground">
                    avg {(classDetections.reduce((sum, d) => sum + d.confidence, 0) / classDetections.length * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* PPE Compliance Details */}
      {Array.isArray(ppe_compliance_results) && ppe_compliance_results.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">PPE Compliance Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {ppe_compliance_results.map((compliance, index) => (
                <div
                  key={compliance.id}
                  className={`p-3 rounded-lg border ${
                    compliance.compliance_status === 'compliant'
                      ? 'bg-green-50 border-green-200'
                      : compliance.compliance_status === 'uncertain'
                        ? 'bg-amber-50 border-amber-200'
                        : 'bg-red-50 border-red-200'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium">Worker #{index + 1}</span>
                    <span
                      className={`text-xs font-medium px-2 py-1 rounded ${
                        compliance.compliance_status === 'compliant'
                          ? 'bg-green-200 text-green-800'
                          : compliance.compliance_status === 'uncertain'
                            ? 'bg-amber-200 text-amber-800'
                            : 'bg-red-200 text-red-800'
                      }`}
                    >
                      {compliance.compliance_status === 'uncertain' 
                        ? 'NEEDS REVIEW' 
                        : compliance.compliance_status.replace('_', ' ').toUpperCase()}
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    <div className="flex items-center gap-1">
                      {compliance.helmet_detected ? (
                        <CheckCircle className="h-3 w-3 text-green-600" />
                      ) : (
                        <AlertTriangle className="h-3 w-3 text-red-600" />
                      )}
                      <span>Helmet: {compliance.helmet_detected ? 'Yes' : 'No'}</span>
                    </div>
                    <div className="flex items-center gap-1">
                      {compliance.vest_detected ? (
                        <CheckCircle className="h-3 w-3 text-green-600" />
                      ) : (
                        <AlertTriangle className="h-3 w-3 text-red-600" />
                      )}
                      <span>Vest: {compliance.vest_detected ? 'Yes' : 'No'}</span>
                    </div>
                    <div className="flex items-center gap-1">
                      {compliance.gloves_detected ? (
                        <CheckCircle className="h-3 w-3 text-green-600" />
                      ) : (
                        <AlertTriangle className="h-3 w-3 text-gray-400" />
                      )}
                      <span>Gloves: {compliance.gloves_detected ? 'Yes' : 'No'}</span>
                    </div>
                    <div className="flex items-center gap-1">
                      {compliance.mask_detected ? (
                        <CheckCircle className="h-3 w-3 text-green-600" />
                      ) : (
                        <AlertTriangle className="h-3 w-3 text-gray-400" />
                      )}
                      <span>Mask: {compliance.mask_detected ? 'Yes' : 'No'}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Processing Time */}
      {detectionResult.summary && (
        <div className="text-xs text-muted-foreground text-center">
          Detected: {detectionResult.summary.total_detections} objects | 
          Workers: {detectionResult.summary.workers_detected} | 
          Violations: {detectionResult.summary.total_violations}
        </div>
      )}
    </div>
  );
}
