import type { ChampionPool as ChampionPoolType } from "../types/comparison";
import { ChampionIcon } from "./ChampionIcon";

interface ChampionPoolProps {
  pool: ChampionPoolType;
}

export function ChampionPool({ pool }: ChampionPoolProps) {
  if (pool.eligibleMatches === 0) {
    return <p className="muted-copy">No champion data available.</p>;
  }
  return (
    <div className="champion-pool">
      <div className="champion-pool__summary">
        <span>
          <strong>{pool.uniqueChampions}</strong> champions
        </span>
        <span>
          Top 3 share <strong>{pool.topThreePickShare?.toFixed(1) ?? "—"}%</strong>
        </span>
      </div>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th scope="col">Champion</th>
              <th scope="col">Games</th>
              <th scope="col">Share</th>
              <th scope="col">Win rate</th>
            </tr>
          </thead>
          <tbody>
            {pool.champions.map((champion) => (
              <tr key={`${champion.championId}-${champion.championName}`}>
                <th scope="row">
                  <span className="champion-name-cell">
                    <ChampionIcon
                      championId={champion.championId}
                      championName={champion.championName}
                    />
                    <span>{champion.championName}</span>
                  </span>
                </th>
                <td>{champion.games}</td>
                <td>{champion.pickShare?.toFixed(1) ?? "—"}%</td>
                <td>{champion.winRate.toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
