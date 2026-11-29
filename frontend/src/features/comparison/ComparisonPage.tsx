import { useMutation } from "@tanstack/react-query";
import { FormEvent, useState } from "react";

import { ComparisonAPIError, createComparison } from "../../api/comparisons";
import { ErrorBanner } from "../../components/ErrorBanner";
import { Field } from "../../components/Field";
import { PlayerSummaryCard } from "../../components/PlayerSummaryCard";
import { RoleComparison } from "../../components/RoleComparison";
import { SharedMatches } from "../../components/SharedMatches";
import { TeamImpactPage } from "../team-impact/TeamImpactPage";
import type {
  ComparisonRequest,
  ComparisonResponse,
  PlayerInput,
  QueueId,
} from "../../types/comparison";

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

const initialPlayers: [PlayerInput, PlayerInput] = [
  { gameName: "", tagLine: "", platform: "euw1" },
  { gameName: "", tagLine: "", platform: "euw1" },
];

function validateTagLine(value: string): boolean {
  return /^[A-Za-z0-9]{2,8}$/.test(value.trim());
}

function validatePlayers(players: [PlayerInput, PlayerInput]): FormErrors {
  const errors: FormErrors = {};
  players.forEach((player, index) => {
    if (!player.gameName.trim()) {
      errors[`${index}-gameName`] = "Enter a game name.";
    } else if (player.gameName.trim().length > 32) {
      errors[`${index}-gameName`] = "Use 32 characters or fewer.";
    }
    if (!validateTagLine(player.tagLine)) {
      errors[`${index}-tagLine`] = "Use 2–8 letters or numbers.";
    }
  });
  const firstIdentity = `${players[0].gameName.trim().toLocaleLowerCase()}#${players[0].tagLine.trim().toLocaleLowerCase()}@${players[0].platform}`;
  const secondIdentity = `${players[1].gameName.trim().toLocaleLowerCase()}#${players[1].tagLine.trim().toLocaleLowerCase()}@${players[1].platform}`;
  if (firstIdentity === secondIdentity) {
    errors.form = "Choose two different Riot IDs.";
  }
  return errors;
}

export function ComparisonPage() {
  const [activeView, setActiveView] = useState<"impact" | "contenders">(
    "impact"
  );
  const [players, setPlayers] = useState<[PlayerInput, PlayerInput]>(initialPlayers);
  const [matchCount, setMatchCount] = useState<10 | 20 | 50>(20);
  const [queueId, setQueueId] = useState<QueueId>(420);
  const [errors, setErrors] = useState<FormErrors>({});
  const [comparison, setComparison] = useState<ComparisonResponse | null>(null);

  const mutation = useMutation({
    mutationFn: (request: ComparisonRequest) => createComparison(request),
    onSuccess: (data) => setComparison(data),
    onError: (error) => {
      if (!(error instanceof ComparisonAPIError)) {
        return;
      }
      const missingErrors: FormErrors = {};
      for (const missingPlayer of error.missingPlayers) {
        if (missingPlayer.index !== 0 && missingPlayer.index !== 1) {
          continue;
        }
        missingErrors[`${missingPlayer.index}-gameName`] =
          `Riot ID not found on ${missingPlayer.platform}.`;
      }
      setErrors(missingErrors);
    },
  });

  function updatePlayer(
    index: 0 | 1,
    field: "gameName" | "tagLine" | "platform",
    value: string
  ) {
    setPlayers((current) => {
      const next = [...current] as [PlayerInput, PlayerInput];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
    setErrors((current) => {
      const next = { ...current };
      delete next[`${index}-${field}`];
      delete next.form;
      return next;
    });
    mutation.reset();
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validatePlayers(players);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setComparison(null);
    mutation.mutate({
      players: players.map((player) => ({
        gameName: player.gameName.trim(),
        tagLine: player.tagLine.trim(),
        platform: player.platform,
      })),
      queueId,
      matchCount,
    });
  }

  const apiError =
    mutation.error instanceof ComparisonAPIError ? mutation.error : null;

  return (
    <div className="app-shell">
      <header className="site-header">
        <a className="brand" href="/" aria-label="Rift Compare home">
          <span className="brand__sigil" aria-hidden="true">
            RC
          </span>
          <span>
            RIFT <strong>COMPARE</strong>
          </span>
        </a>
        <span className="header-note">Role-aware match analysis</span>
      </header>

      <main>
        <section className="hero">
          <div className="hero__copy">
            <p className="eyebrow">Beyond the scoreboard</p>
            <h1>
              Compare the game,
              <br />
              <span>not the lane.</span>
            </h1>
            <p className="hero__lede">
              Two Riot IDs. Recent ranked matches. Clear, role-aware measurements
              with shared same-team matches kept separate.
            </p>
          </div>
          <div className="hero__graphic" aria-hidden="true">
            <span className="hero__orbit hero__orbit--one" />
            <span className="hero__orbit hero__orbit--two" />
            <span className="hero__diamond">VS</span>
          </div>
        </section>

        <nav
          aria-label="Analysis mode"
          className="workspace-tabs"
          role="tablist"
        >
          <button
            aria-selected={activeView === "impact"}
            className="workspace-tab"
            onClick={() => setActiveView("impact")}
            role="tab"
            type="button"
          >
            Check games with other players
          </button>
          <button
            aria-selected={activeView === "contenders"}
            className="workspace-tab"
            onClick={() => setActiveView("contenders")}
            role="tab"
            type="button"
          >
            Choose contenders
          </button>
        </nav>

        {activeView === "impact" ? (
          <TeamImpactPage />
        ) : (
          <>
          <form className="search-panel" onSubmit={handleSubmit} noValidate>
          <div className="search-panel__heading">
            <div>
              <span className="step-number">01</span>
              <h2>Choose the contenders</h2>
            </div>
            <p>Riot ID format: game name and tag line.</p>
          </div>

          <div className="player-inputs">
            {players.map((player, index) => {
              const playerIndex = index as 0 | 1;
              return (
                <fieldset className="player-fieldset" key={index}>
                  <legend>
                    <span className={`player-dot player-dot--${index}`} />
                    Player {index + 1}
                  </legend>
                  <Field
                    autoComplete="off"
                    error={errors[`${index}-gameName`]}
                    id={`player-${index}-game-name`}
                    label="Game name"
                    maxLength={32}
                    onChange={(event) =>
                      updatePlayer(playerIndex, "gameName", event.target.value)
                    }
                    placeholder={index === 0 ? "Hide on bush" : "Faker"}
                    spellCheck={false}
                    value={player.gameName}
                  />
                  <Field
                    autoComplete="off"
                    error={errors[`${index}-tagLine`]}
                    id={`player-${index}-tag-line`}
                    label="Tag line"
                    maxLength={8}
                    onChange={(event) =>
                      updatePlayer(playerIndex, "tagLine", event.target.value)
                    }
                    placeholder={index === 0 ? "EUW" : "KR1"}
                    spellCheck={false}
                    value={player.tagLine}
                  />
                  <label className="field" htmlFor={`player-${index}-platform`}>
                    <span className="field__label">Platform</span>
                    <select
                      id={`player-${index}-platform`}
                      onChange={(event) =>
                        updatePlayer(playerIndex, "platform", event.target.value)
                      }
                      value={player.platform}
                    >
                      {platforms.map(([value, label]) => (
                        <option key={value} value={value}>
                          {label} ({value.toUpperCase()})
                        </option>
                      ))}
                    </select>
                  </label>
                </fieldset>
              );
            })}
            <div className="versus-mark" aria-hidden="true">
              VS
            </div>
          </div>

          <div className="search-controls">
            <label className="compact-field">
              <span>Queue</span>
              <select
                aria-label="Queue"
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
            <label className="compact-field">
              <span>Matches per player</span>
              <select
                aria-label="Matches per player"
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
              {mutation.isPending ? (
                <>
                  <span className="spinner" aria-hidden="true" />
                  Analysing matches
                </>
              ) : (
                <>
                  Compare players
                  <span aria-hidden="true">↗</span>
                </>
              )}
            </button>
          </div>
          {errors.form ? (
            <p className="form-error" role="alert">
              {errors.form}
            </p>
          ) : null}
        </form>

        <div aria-live="polite" className="results-region">
          {mutation.isPending ? (
            <div className="loading-panel">
              <span className="loader-rune" aria-hidden="true" />
              <p>Resolving accounts, caching unique matches, calculating roles…</p>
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

          {comparison ? (
          <div className="comparison-results">
            <div className="results-header">
              <div>
                <p className="eyebrow">02 · Analysis ready</p>
                <h2>Performance profiles</h2>
              </div>
              <p>
                {comparison.request.matchCountRequested} requested per player ·{" "}
                {comparison.request.queueName}
              </p>
            </div>

            {comparison.warnings.length > 0 ? (
              <div className="warning-list" aria-label="Data warnings">
                {comparison.warnings.map((warning) => (
                  <p className={`warning warning--${warning.severity}`} key={warning.code}>
                    <span aria-hidden="true">
                      {warning.severity === "warning" ? "△" : "i"}
                    </span>
                    {warning.message}
                  </p>
                ))}
              </div>
            ) : null}

            <div className="player-grid">
              {comparison.players.map((player, index) => (
                <PlayerSummaryCard
                  index={index}
                  key={player.puuid}
                  player={player}
                />
              ))}
            </div>

                <RoleComparison
                  comparison={comparison}
                  key={comparison.generatedAt}
                />
            <SharedMatches comparison={comparison} />

            <footer className="methodology">
              <strong>How roles are classified</strong>
              <span>{comparison.methodology.roleSource}.</span>
              <span>
                Pick share: {comparison.methodology.pickShareDenominator}.
              </span>
              <span>{comparison.methodology.sharedMatchDefinition}</span>
              <span>{comparison.methodology.impactRatingMethodology}</span>
            </footer>
          </div>
          ) : null}
          </>
        )}
      </main>

      <footer className="site-footer">
        <span>Rift Compare</span>
        <span>Not endorsed by Riot Games.</span>
      </footer>
    </div>
  );
}
