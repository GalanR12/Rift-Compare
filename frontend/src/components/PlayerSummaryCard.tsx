import type { MetricKey, PlayerProfile } from "../types/comparison";
import { ChampionPool } from "./ChampionPool";
import { formatMetric } from "./MetricRow";
import { RoleDistribution } from "./RoleDistribution";

interface PlayerSummaryCardProps {
  index: number;
  player: PlayerProfile;
}

const keyMetrics: Array<{ key: MetricKey; label: string }> = [
  { key: "kda", label: "KDA" },
  { key: "killParticipation", label: "Kill participation" },
  { key: "goldPerMinute", label: "Gold / min" },
  { key: "damagePerMinute", label: "Damage / min" },
  { key: "visionPerMinute", label: "Vision / min" },
  { key: "deaths", label: "Deaths" },
];

export function PlayerSummaryCard({ index, player }: PlayerSummaryCardProps) {
  const summary = player.summary;
  return (
    <article className="summary-card">
      <div className="summary-card__topline">
        <span className={`player-mark player-mark--${index}`} aria-hidden="true">
          {player.riotId.slice(0, 1).toUpperCase()}
        </span>
        <div>
          <p className="eyebrow">Player {index + 1}</p>
          <h2>{player.riotId}</h2>
          <p className="summary-card__meta">
            {player.platform.toUpperCase()} · synced{" "}
            {new Intl.DateTimeFormat(undefined, {
              dateStyle: "medium",
              timeStyle: "short",
            }).format(new Date(player.lastSyncedAt))}
          </p>
        </div>
      </div>

      <div className="headline-stats">
        <div>
          <strong>{summary.sampleSize}</strong>
          <span>games analysed</span>
        </div>
        <div>
          <strong>{summary.winRate?.toFixed(1) ?? "—"}%</strong>
          <span>win rate</span>
        </div>
        <div>
          <strong>{summary.kda?.toFixed(2) ?? "—"}</strong>
          <span>KDA</span>
        </div>
      </div>

      {summary.sampleSize === 0 ? (
        <p className="empty-callout">
          No recent matches were returned for the selected queue.
        </p>
      ) : (
        <>
          <dl className="stat-grid">
            {keyMetrics.map((metric) => (
              <div key={metric.key}>
                <dt>{metric.label}</dt>
                <dd>
                  {formatMetric(metric.key, summary.averages[metric.key])}
                </dd>
              </div>
            ))}
          </dl>
          <section className="card-section" aria-labelledby={`roles-${index}`}>
            <div className="section-heading">
              <h3 id={`roles-${index}`}>Role distribution</h3>
              <span>{summary.sampleSize} eligible</span>
            </div>
            <RoleDistribution entries={summary.roleDistribution} />
          </section>
          <section className="card-section" aria-labelledby={`champions-${index}`}>
            <div className="section-heading">
              <h3 id={`champions-${index}`}>Champion pool</h3>
              <span>Pick share uses eligible matches</span>
            </div>
            <ChampionPool pool={summary.championPool} />
          </section>
        </>
      )}
    </article>
  );
}
