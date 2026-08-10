import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface KpiCardProps {
  label: string;
  value: string;
  hint?: string;
  /** Signed percentage change; sign drives the "+"/"-" prefix. */
  trend?: { value: number; positive: boolean };
}

export function KpiCard({ label, value, hint, trend }: KpiCardProps) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle>{label}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-semibold">{value}</div>
        {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
        {trend && (
          <p
            className={cn("mt-1 text-xs", trend.positive ? "text-emerald-500" : "text-destructive")}
          >
            {trend.value > 0 ? "+" : ""}
            {trend.value.toFixed(1)}% vs last period
          </p>
        )}
      </CardContent>
    </Card>
  );
}
