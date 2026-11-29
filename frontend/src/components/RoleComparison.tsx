import { useState } from "react";

import type {
  ComparisonResponse,
  MetricKey,
  SameRoleComparison,
} from "../types/comparison";
import { MetricRow } from "./MetricRow";

interface RoleComparisonProps {
  comparison: ComparisonResponse;
}

function roleTabLabel(roleComparison: SameRoleComparison): string {
  return roleComparison.label;
}

export function RoleComparison({ comparison }: RoleComparisonProps) {
  const [activeRole, setActiveRole] = useState(
    comparison.sameRoleComparisons[0]?.role ?? ""
  );

  if (comparison.sameRoleComparisons.length === 0) {
    return (
      <section className="panel unavailable-panel" aria-labelledby="role-title">
        <div>
          <p className="eyebrow">Aggregate comparison</p>
          <h2 id="role-title">No valid same-role comparison</h2>
          <p>
            Both player profiles remain available, but there is not enough
            evidence to compare them as equivalent roles.
          </p>
        </div>
        <div className="unavailable-list">
          {comparison.unavailableSameRoleComparisons.map((item) => (
            <div key={item.role ?? item.label}>
              <strong>{item.label}</strong>
              <span>{item.reason}</span>
            </div>
          ))}
        </div>
      </section>
    );
  }

  const active =
    comparison.sameRoleComparisons.find((item) => item.role === activeRole) ??
    comparison.sameRoleComparisons[0];
  const [first, second] = active.players;
  const metricKeys = Object.keys(first.primaryMetrics) as MetricKey[];
  const firstPlayer = comparison.players[0];
  const secondPlayer = comparison.players[1];

  return (
    <section className="panel comparison-panel" aria-labelledby="role-title">
      <div className="comparison-panel__heading">
        <div>
          <p className="eyebrow">Aggregate comparison</p>
          <h2 id="role-title">Compare like with like</h2>
          <p>
            Independent matches in the same role. This is not a direct matchup.
          </p>
        </div>
        <span className="queue-badge">{comparison.request.queueName}</span>
      </div>

      <div
        aria-label="Shared roles"
        className="role-tabs"
        role="tablist"
      >
        {comparison.sameRoleComparisons.map((roleComparison) => (
          <button
            aria-selected={active.role === roleComparison.role}
            className="role-tab"
            key={roleComparison.role}
            onClick={() => setActiveRole(roleComparison.role)}
            role="tab"
            type="button"
          >
            {roleTabLabel(roleComparison)}
          </button>
        ))}
      </div>

      {active.lowSample ? (
        <div className="low-sample-banner" role="status">
          <strong>Low sample warning</strong>
          Fewer than 10 role matches for at least one player. Treat differences
          as directional, not conclusive.
        </div>
      ) : null}

      <div className="comparison-table" role="table" aria-label={active.label}>
        <div className="comparison-table__header" role="row">
          <div role="columnheader">
            <span>{firstPlayer.riotId}</span>
            <small>{first.sampleSize} games</small>
          </div>
          <span role="columnheader">Measurement</span>
          <div role="columnheader">
            <span>{secondPlayer.riotId}</span>
            <small>{second.sampleSize} games</small>
          </div>
        </div>
        <div className="win-rate-row" role="row">
          <span role="cell">{first.summary.winRate?.toFixed(1) ?? "—"}%</span>
          <span role="cell">Win rate</span>
          <span role="cell">{second.summary.winRate?.toFixed(1) ?? "—"}%</span>
        </div>
        {metricKeys.map((key) => (
          <MetricRow
            first={first.primaryMetrics[key]}
            key={key}
            label={first.primaryMetricLabels[key] ?? key}
            metricKey={key}
            second={second.primaryMetrics[key]}
          />
        ))}
      </div>
      <p className="measurement-note">
        Side-by-side measurements only. Higher is not automatically better for
        every metric.
      </p>
    </section>
  );
}
