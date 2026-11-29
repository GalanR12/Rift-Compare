import { useMutation } from "@tanstack/react-query";
import { FormEvent, useState } from "react";

import { ComparisonAPIError } from "../../api/comparisons";
import { createTeamImpact } from "../../api/teamImpact";
import { ChampionIcon } from "../../components/ChampionIcon";
import { ErrorBanner } from "../../components/ErrorBanner";
import { Field } from "../../components/Field";
import type { PlayerInput, QueueId } from "../../types/comparison";
import type {
  TeamImpactPlayer,
  TeamImpactRequest,
  TeamImpactResponse,
} from "../../types/teamImpact";

const platforms = [
  ["euw1", "EU West"],
  ["eun1", "EU Nordic & East"],
  ["na1", "North America"],
  ["kr", "Korea"],
  ["br1", "Brazil"],
  ["jp1", "Japan"],
  ["la1", "Latin America North"],
  ["la2", "Latin America South"],
  ["oc1", "Oceania"],
  ["tr1", "Turkey"],
  ["ru", "Russia"],
] as const;

const queues = [
  [420, "Ranked Solo/Duo"],
  [440, "Ranked Flex"],
] as const;

type FormErrors = Record<string, string>;

const initialPlayer: PlayerInput = {
  gameName: "",
  tagLine: "",
  platform: "euw1",
};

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

function validatePlayer(player: PlayerInput): FormErrors {
  const errors: FormErrors = {};
  if (!player.gameName.trim()) {
    errors.gameName = "Enter a game name.";
  } else if (player.gameName.trim().length > 32) {
    errors.gameName = "Use 32 characters or fewer.";
  }
  if (!/^[A-Za-z0-9]{2,8}$/.test(player.tagLine.trim())) {
    errors.tagLine = "Use 2–8 letters or numbers.";
  }
  return errors;
}

function PlayerImpactCard({ player }: { player: TeamImpactPlayer }) {
  const rankClass = player.rankLabel === "TROLL XD" ? "is-troll" : "";
  return (
    <article className={`impact-player-card ${rankClass}`}>
      <div className="impact-player-card__rank">
        <span>{player.rankLabel}</span>
        <strong>{player.impactScore.toFixed(1)}</strong>
      </div>
      <div className="impact-player-card__identity">
        <ChampionIcon
          championId={player.championId}
          championName={player.championName}
        />
        <div>
          <h3>{player.riotId}</h3>
          <p>
            {player.championName} · {player.roleLabel}
          </p>
        </div>
      </div>
      <dl className="impact-stat-grid">
        <div>
          <dt>K / D / A</dt>
          <dd>
            {player.kills} / {player.deaths} / {player.assists}
          </dd>
        </div>
        <div>
          <dt>KDA</dt>
          <dd>{player.kda.toFixed(2)}</dd>
        </div>
        <div>
          <dt>Kill participation</dt>
          <dd>{player.killParticipation?.toFixed(1) ?? "—"}%</dd>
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
          <dt>{player.role === "SUPPORT" ? "Vision" : "CS"}</dt>
          <dd>
            {player.role === "SUPPORT"
              ? player.visionScore
              : player.cs.toLocaleString()}
          </dd>
        </div>
        <div>
          <dt>Objective credit</dt>
          <dd>{player.objectiveParticipationPoints.toFixed(1)}</dd>
        </div>
        <div>
          <dt>Heal + shield</dt>
          <dd>
            {(
              player.healingToTeammates + player.shieldingToTeammates
            ).toLocaleString()}
          </dd>
        </div>
        <div>
          <dt>CC time</dt>
          <dd>{player.ccTimeSeconds.toLocaleString()}s</dd>
        </div>
        {player.role === "JUNGLE" ? (
          <div>
            <dt>Team objectives</dt>
            <dd>{player.teamObjectivesSecured}</dd>
          </div>
        ) : null}
      </dl>
      <div className="impact-factor-list">
        <div>
          <span>Strongest</span>
          {player.strengths.map((factor) => (
            <small key={factor.key}>
              {factor.label} {factor.contribution.toFixed(1)}
            </small>
          ))}
        </div>
        <div>
          <span>Weakest</span>
          {player.weaknesses.map((factor) => (
            <small key={factor.key}>
              {factor.label} {factor.contribution.toFixed(1)}
            </small>
          ))}
        </div>
      </div>
    </article>
  );
}

export function TeamImpactPage() {
  const [player, setPlayer] = useState<PlayerInput>(initialPlayer);
  const [queueId, setQueueId] = useState<QueueId>(420);
  const [matchCount, setMatchCount] = useState<10 | 20 | 50>(20);
  const [errors, setErrors] = useState<FormErrors>({});
  const [analysis, setAnalysis] = useState<TeamImpactResponse | null>(null);
  const [selectedMatchId, setSelectedMatchId] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: (request: TeamImpactRequest) => createTeamImpact(request),
    onSuccess: (data) => {
      setAnalysis(data);
      setSelectedMatchId(data.games[0]?.matchId ?? null);
    },
    onError: (error) => {
      if (
        error instanceof ComparisonAPIError &&
        error.code === "riot_account_not_found"
      ) {
        setErrors({ gameName: "Riot ID not found." });
      }
    },
  });

  const apiError =
    mutation.error instanceof ComparisonAPIError ? mutation.error : null;
  const selectedGame =
    analysis?.games.find((game) => game.matchId === selectedMatchId) ?? null;

  function updatePlayer(field: "gameName" | "tagLine" | "platform", value: string) {
    setPlayer((current) => ({ ...current, [field]: value }));
    setErrors((current) => {
      const next = { ...current };
      delete next[field];
      return next;
    });
    mutation.reset();
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validatePlayer(player);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setAnalysis(null);
    mutation.mutate({
      player: {
        gameName: player.gameName.trim(),
        tagLine: player.tagLine.trim(),
        platform: player.platform,
      },
      queueId,
      matchCount,
    });
  }

  return (
    <div className="team-impact-page">
      <form className="search-panel" onSubmit={handleSubmit} noValidate>
        <div className="search-panel__heading">
          <div>
            <span className="step-number">01</span>
            <h2>Check games with other players</h2>
          </div>
          <p>Rank all five teammates from a selected game.</p>
        </div>
        <div className="team-impact-form">
          <Field
            autoComplete="off"
            error={errors.gameName}
            id="impact-game-name"
            label="Game name"
            maxLength={32}
            onChange={(event) => updatePlayer("gameName", event.target.value)}
            placeholder="Hide on bush"
            spellCheck={false}
            value={player.gameName}
          />
          <Field
            autoComplete="off"
            error={errors.tagLine}
            id="impact-tag-line"
            label="Tag line"
            maxLength={8}
            onChange={(event) => updatePlayer("tagLine", event.target.value)}
            placeholder="EUW"
            spellCheck={false}
            value={player.tagLine}
          />
          <label className="compact-field" htmlFor="impact-platform">
            <span>Platform</span>
            <select
              id="impact-platform"
              onChange={(event) => updatePlayer("platform", event.target.value)}
              value={player.platform}
            >
              {platforms.map(([value, label]) => (
                <option key={value} value={value}>
                  {label} ({value.toUpperCase()})
                </option>
              ))}
            </select>
          </label>
          <label className="compact-field" htmlFor="impact-queue">
            <span>Queue</span>
            <select
              id="impact-queue"
              onChange={(event) =>
                setQueueId(Number(event.target.value) as QueueId)
              }
              value={queueId}
            >
              {queues.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label className="compact-field" htmlFor="impact-match-count">
            <span>Matches</span>
            <select
              id="impact-match-count"
              onChange={(event) =>
                setMatchCount(Number(event.target.value) as 10 | 20 | 50)
              }
              value={matchCount}
            >
              <option value={10}>10</option>
              <option value={20}>20</option>
              <option value={50}>50</option>
            </select>
          </label>
          <button
            className="primary-button"
            disabled={mutation.isPending}
            type="submit"
          >
            {mutation.isPending ? "Loading games…" : "Check games"}
          </button>
        </div>
      </form>

      <div aria-live="polite" className="results-region">
        {mutation.isPending ? (
          <div className="loading-panel">
            <span className="loader-rune" aria-hidden="true" />
            <p>Resolving matches and calculating team impact…</p>
          </div>
        ) : null}
        {apiError ? (
          <ErrorBanner
            code={apiError.code}
            message={apiError.message}
            retryAfterSeconds={apiError.retryAfterSeconds}
          />
        ) : null}
      </div>

      {analysis ? (
        <div className="team-impact-results">
          <div className="results-header">
            <div>
              <p className="eyebrow">02 · Team analysis ready</p>
              <h2>{analysis.player.riotId}</h2>
            </div>
            <p>
              {analysis.games.length} eligible games · {analysis.request.queueName}
            </p>
          </div>

          {analysis.games.length === 0 ? (
            <p className="empty-callout">
              No eligible games were found for the selected queue.
            </p>
          ) : (
            <>
              <label className="compact-field game-selector">
                <span>Select game</span>
                <select
                  aria-label="Select game"
                  onChange={(event) => setSelectedMatchId(event.target.value)}
                  value={selectedGame?.matchId ?? ""}
                >
                  {analysis.games.map((game) => (
                    <option key={game.matchId} value={game.matchId}>
                      {formatDate(game.startedAt)} · {formatDuration(game.durationSeconds)} ·{" "}
                      {game.win ? "Win" : "Loss"}
                    </option>
                  ))}
                </select>
              </label>

              {selectedGame ? (
                <section className="panel team-ranking-panel">
                  <div className="comparison-panel__heading">
                    <div>
                      <p className="eyebrow">Team ranking</p>
                      <h2>{selectedGame.win ? "Victory" : "Defeat"}</h2>
                      <p>
                        {selectedGame.gameVersion} ·{" "}
                        {formatDuration(selectedGame.durationSeconds)}
                      </p>
                    </div>
                  </div>
                  {!selectedGame.timelineAvailable ? (
                    <p className="warning warning--warning">
                      Match Timeline was unavailable, so objective metrics were
                      excluded and the remaining weights were renormalized.
                    </p>
                  ) : null}
                  <div className="impact-player-grid">
                    {selectedGame.players.map((impactPlayer) => (
                      <PlayerImpactCard
                        key={impactPlayer.puuid}
                        player={impactPlayer}
                      />
                    ))}
                  </div>
                </section>
              ) : null}

              <section className="panel teammate-summary-panel">
                <div className="comparison-panel__heading">
                  <div>
                    <p className="eyebrow">Across selected games</p>
                    <h2>Teammate summary</h2>
                  </div>
                </div>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th scope="col">Teammate</th>
                        <th scope="col">Games</th>
                        <th scope="col">Win rate</th>
                        <th scope="col">Avg rank</th>
                        <th scope="col">Avg impact</th>
                        <th scope="col">MVP</th>
                        <th scope="col">TROLL XD</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analysis.teammateSummary.map((teammate) => (
                        <tr key={teammate.puuid}>
                          <th scope="row">{teammate.riotId}</th>
                          <td>{teammate.gamesTogether}</td>
                          <td>{teammate.winRate.toFixed(1)}%</td>
                          <td>{teammate.averageTeamRank.toFixed(1)}</td>
                          <td>{teammate.averageImpactScore.toFixed(1)}</td>
                          <td>{teammate.mvpCount}</td>
                          <td>{teammate.trollCount}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
        </div>
      ) : null}
    </div>
  );
}
