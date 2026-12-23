import { useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { 
  AlertTriangle, 
  CheckCircle, 
  XCircle, 
  AlertCircle,
  Loader2 
} from 'lucide-react';
import { SafetyViolationSummary } from '@/types/media';
import { mediaService } from '@/services/media.service';

interface ViolationReviewCardProps {
  violation: SafetyViolationSummary;
  onReviewComplete: () => void;
}

export function ViolationReviewCard({ violation, onReviewComplete }: ViolationReviewCardProps) {
  const [reviewNotes, setReviewNotes] = useState(violation.reviewer_notes || '');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleReview = async (status: 'confirmed' | 'rejected' | 'false_positive') => {
    setError(null);
    setIsSubmitting(true);

    try {
      await mediaService.reviewViolation(violation.id, {
        review_status: status,
        reviewer_notes: reviewNotes.trim() || undefined,
      });

      onReviewComplete();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to submit review');
    } finally {
      setIsSubmitting(false);
    }
  };

  const getSeverityColor = (severity: string) => {
    const colors: Record<string, string> = {
      low: 'bg-gray-100 text-gray-800',
      medium: 'bg-yellow-100 text-yellow-800',
      high: 'bg-orange-100 text-orange-800',
      critical: 'bg-red-100 text-red-800',
    };
    return colors[severity.toLowerCase()] || 'bg-gray-100 text-gray-800';
  };

  const getReviewStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      pending: 'bg-blue-100 text-blue-800',
      confirmed: 'bg-green-100 text-green-800',
      rejected: 'bg-red-100 text-red-800',
      false_positive: 'bg-orange-100 text-orange-800',
    };
    return colors[status.toLowerCase()] || 'bg-gray-100 text-gray-800';
  };

  const getReviewStatusIcon = (status: string) => {
    switch (status.toLowerCase()) {
      case 'confirmed':
        return <CheckCircle className="h-4 w-4" />;
      case 'rejected':
        return <XCircle className="h-4 w-4" />;
      case 'false_positive':
        return <AlertCircle className="h-4 w-4" />;
      default:
        return <AlertTriangle className="h-4 w-4" />;
    }
  };

  const isPending = violation.review_status === 'pending';

  return (
    <Card className={`${!isPending ? 'opacity-75' : ''}`}>
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <CardTitle className="text-sm flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-orange-600" />
              {violation.violation_type.replace('_', ' ').toUpperCase()}
            </CardTitle>
            <p className="text-xs text-muted-foreground mt-1">
              Violation ID: {violation.id}
            </p>
          </div>
          <div className="flex flex-col items-end gap-2">
            <span className={`px-2 py-1 rounded text-xs font-medium ${getSeverityColor(violation.severity)}`}>
              {violation.severity.toUpperCase()}
            </span>
            <span className={`px-2 py-1 rounded text-xs font-medium flex items-center gap-1 ${getReviewStatusColor(violation.review_status)}`}>
              {getReviewStatusIcon(violation.review_status)}
              {violation.review_status.replace('_', ' ').toUpperCase()}
            </span>
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {/* Violation Details */}
        <div>
          <p className="text-sm mb-2">{violation.description}</p>
          <p className="text-xs text-muted-foreground">
            AI Confidence: {(violation.confidence * 100).toFixed(0)}%
          </p>
        </div>

        {/* Existing Review */}
        {!isPending && violation.reviewer_notes && (
          <div className="p-3 bg-gray-50 rounded-lg border">
            <p className="text-xs font-medium text-muted-foreground mb-1">Review Notes:</p>
            <p className="text-sm">{violation.reviewer_notes}</p>
            {violation.reviewed_at && (
              <p className="text-xs text-muted-foreground mt-2">
                Reviewed: {new Date(violation.reviewed_at).toLocaleString()}
              </p>
            )}
          </div>
        )}

        {/* Review Form (only for pending) */}
        {isPending && (
          <>
            <div>
              <label className="text-sm font-medium mb-2 block">
                Review Notes (Optional)
              </label>
              <Textarea
                value={reviewNotes}
                onChange={(e) => setReviewNotes(e.target.value)}
                placeholder="Add notes about this violation review..."
                rows={3}
                disabled={isSubmitting}
              />
            </div>

            <div className="flex gap-2">
              <Button
                onClick={() => handleReview('confirmed')}
                disabled={isSubmitting}
                className="flex-1 bg-green-600 hover:bg-green-700"
                size="sm"
              >
                {isSubmitting ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <CheckCircle className="h-4 w-4 mr-2" />
                )}
                Confirm
              </Button>
              <Button
                onClick={() => handleReview('rejected')}
                disabled={isSubmitting}
                variant="outline"
                className="flex-1"
                size="sm"
              >
                {isSubmitting ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <XCircle className="h-4 w-4 mr-2" />
                )}
                Reject
              </Button>
              <Button
                onClick={() => handleReview('false_positive')}
                disabled={isSubmitting}
                variant="outline"
                className="flex-1"
                size="sm"
              >
                {isSubmitting ? (
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                ) : (
                  <AlertCircle className="h-4 w-4 mr-2" />
                )}
                False Positive
              </Button>
            </div>
          </>
        )}

        {/* Error Display */}
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg flex items-start gap-2">
            <AlertCircle className="h-5 w-5 text-red-600 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-red-700">{error}</p>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
