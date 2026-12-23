import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { AlertTriangle } from 'lucide-react';

export function Violations() {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-3xl font-bold tracking-tight">Safety Violations</h2>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Violations List</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <AlertTriangle className="h-12 w-12 text-muted-foreground mb-4" />
            <p className="text-muted-foreground">
              Violation tracking will be available in Milestone 4.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
