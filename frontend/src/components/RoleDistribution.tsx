import type { RoleDistributionEntry } from "../types/comparison";

interface RoleDistributionProps {
  entries: RoleDistributionEntry[];
}

export function RoleDistribution({ entries }: RoleDistributionProps) {
  if (entries.length === 0) {
    return <p className="muted-copy">No role data available.</p>;
  }
  return (
    <div
      aria-label="Role distribution"
      className="role-distribution"
      role="img"
    >
      {entries.map((entry) => (
        <div className="role-distribution__row" key={entry.role}>
          <span className="role-distribution__label">{entry.label}</span>
          <div
            aria-label={`${entry.label}: ${entry.pickShare}% of ${entry.games} games`}
            className="role-distribution__track"
          >
            <span
              className={`role-distribution__fill role-distribution__fill--${entry.role.toLowerCase()}`}
              style={{ width: `${entry.pickShare}%` }}
            />
          </div>
          <span className="role-distribution__value">
            {entry.pickShare.toFixed(1)}%
          </span>
        </div>
      ))}
    </div>
  );
}
