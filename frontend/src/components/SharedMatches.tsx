import type {
  ComparisonResponse,
  SharedMatch,
} from "../types/comparison";
import { ChampionIcon } from "./ChampionIcon";

interface SharedMatchesProps {
  comparison: ComparisonResponse;
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function formatDuration(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  const remainder = Math.round(seconds % 60)
    .toString()
    .padStart(2, "0");
  return `${minutes}:${remainder}`;
}

function MatchCard({
  match,
  players,
}: {
  match: SharedMatch;
  players: ComparisonResponse["players"];
}) {
  return (
    <article className="match-card">
      <div className="match-card__header">
        <div>
          <span className="match-card__date">{formatDate(match.startedAt)}</span>
          <span>{match.gameVersion}</span>
        </div>
        <div>
          <span>{formatDuration(match.durationSeconds)}</span>
          <span className={match.win ? "result-win" : "result-loss"}>
            {match.win ? "Win together" : "Loss together"}
          </span>
        </div>
      </div>
      <div className="match-card__sides">
        {match.players.map((player) => {
          const profile = players.find((item) => item.puuid === player.puuid);
          const breakdown = player.impactBreakdown;
          return (
            <div
              className={`match-card__player ${match.win ? "is-win" : "is-loss"}`}
              key={`${match.matchId}-${player.puuid}`}
            >
              <div className="match-card__identity">
                <ChampionIcon
                  championId={player.championId}
                  championName={player.championName}
                />
                <div>
                  <span className="match-card__riot-id">
                    {profile?.riotId ?? "Player"}
                  </span>
                  <strong>{player.championName}</strong>
                  <span className="match-card__role">{player.roleLabel}</span>
                </div>
              </div>
              <div
                aria-label={`Co-op impact ${player.impactRating.toFixed(1)} out of 100`}
                className="impact-rating"
              >
                <strong>{player.impactRating.toFixed(1)}</strong>
                <span>Co-op impact</span>
              </div>
              <dl>
                <div>
                  <dt>K / D / A</dt>
                  <dd>
                    {player.kills} / {player.deaths} / {player.assists}
                  </dd>
                </div>
                <div>
                  <dt>Kill participation</dt>
                  <dd>
                    {player.killParticipation?.toFixed(1) ?? "—"}%
                  </dd>
                </div>
                <div>
                  <dt>CS</dt>
                  <dd>{player.cs}</dd>
                </div>
                <div>
                  <dt>Damage</dt>
                  <dd>{player.damageToChampions.toLocaleString()}</dd>
                </div>
                <div>
                  <dt>Vision</dt>
                  <dd>{player.visionScore}</dd>
                </div>
              </dl>
              <p className="impact-breakdown">
                KP {breakdown.killParticipation.toFixed(0)} · Damage{" "}
                {breakdown.damageShare.toFixed(0)} · Gold{" "}
                {breakdown.goldShare.toFixed(0)} · Vision{" "}
                {breakdown.visionShare.toFixed(0)} · Survival{" "}
                {breakdown.survival.toFixed(0)}
              </p>
            </div>
          );
        })}
      </div>
    </article>
  );
}

export function SharedMatches({ comparison }: SharedMatchesProps) {
  return (
    <section className="panel shared-panel" aria-labelledby="shared-title">
      <div className="comparison-panel__heading">
        <div>
          <p className="eyebrow">Games played together</p>
          <h2 id="shared-title">Shared matches</h2>
          <p>
            Matches where both players were on the same team. The impact score
            is a transparent heuristic, not an official Riot rating.
          </p>
        </div>
        <span className="count-badge">{comparison.sharedMatches.length}</span>
      </div>
      {comparison.sharedMatches.length === 0 ? (
        <p className="empty-callout">
          No matches where both players played together were found in this
          sample.
        </p>
      ) : (
        <div className="match-list">
          {comparison.sharedMatches.map((match) => (
            <MatchCard
              key={match.matchId}
              match={match}
              players={comparison.players}
            />
          ))}
        </div>
      )}
    </section>
  );
}
