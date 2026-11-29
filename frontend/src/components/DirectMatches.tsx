import type { ComparisonResponse, DirectMatch } from "../types/comparison";

interface DirectMatchesProps {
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
  match: DirectMatch;
  players: ComparisonResponse["players"];
}) {
  return (
    <article className="match-card">
      <div className="match-card__header">
        <div>
          <span className="match-card__date">{formatDate(match.startedAt)}</span>
          <span>{match.gameVersion}</span>
        </div>
        <span>{formatDuration(match.durationSeconds)}</span>
      </div>
      <div className="match-card__sides">
        {match.players.map((player, index) => (
          <div
            className={`match-card__player ${player.win ? "is-win" : "is-loss"}`}
            key={`${match.matchId}-${index}`}
          >
            <div>
              <span className="match-card__riot-id">{players[index].riotId}</span>
              <strong>{player.championName}</strong>
              <span className="match-card__role">{player.roleLabel}</span>
            </div>
            <span className={player.win ? "result-win" : "result-loss"}>
              {player.win ? "Win" : "Loss"}
            </span>
            <dl>
              <div>
                <dt>K / D / A</dt>
                <dd>
                  {player.kills} / {player.deaths} / {player.assists}
                </dd>
              </div>
              <div>
                <dt>Gold</dt>
                <dd>{player.goldEarned.toLocaleString()}</dd>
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
          </div>
        ))}
      </div>
    </article>
  );
}

export function DirectMatches({ comparison }: DirectMatchesProps) {
  return (
    <section className="panel direct-panel" aria-labelledby="direct-title">
      <div className="comparison-panel__heading">
        <div>
          <p className="eyebrow">Direct head-to-head</p>
          <h2 id="direct-title">Shared matches</h2>
          <p>Exact games where both players were on opposite teams.</p>
        </div>
        <span className="count-badge">{comparison.directMatches.length}</span>
      </div>
      {comparison.directMatches.length === 0 ? (
        <p className="empty-callout">
          No direct head-to-head matches were found in this sample.
        </p>
      ) : (
        <div className="match-list">
          {comparison.directMatches.map((match) => (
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
