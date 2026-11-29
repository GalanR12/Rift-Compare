import type { MetricKey } from "../types/comparison";

interface MetricRowProps {
  label: string;
  metricKey: MetricKey;
  first: number | null | undefined;
  second: number | null | undefined;
}

const percentMetrics = new Set<MetricKey>(["killParticipation"]);

export function formatMetric(
  key: MetricKey,
  value: number | null | undefined
): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }
  if (key === "gameDurationSeconds") {
    const minutes = Math.floor(value / 60);
    const seconds = Math.round(value % 60)
      .toString()
      .padStart(2, "0");
    return `${minutes}:${seconds}`;
  }
  if (percentMetrics.has(key)) {
    return `${value.toFixed(1)}%`;
  }
  if (key === "kda") {
    return value.toFixed(2);
  }
  return value.toFixed(1);
}

export function MetricRow({ first, label, metricKey, second }: MetricRowProps) {
  return (
    <div className="metric-row">
      <span className="metric-row__value">{formatMetric(metricKey, first)}</span>
      <span className="metric-row__label">{label}</span>
      <span className="metric-row__value">{formatMetric(metricKey, second)}</span>
    </div>
  );
}
