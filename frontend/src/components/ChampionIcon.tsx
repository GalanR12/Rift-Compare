import { useState } from "react";

interface ChampionIconProps {
  championId: number;
  championName: string;
}

export function ChampionIcon({
  championId,
  championName,
}: ChampionIconProps) {
  const [failed, setFailed] = useState(false);
  const fallback = championName.trim().charAt(0).toUpperCase() || "?";

  return (
    <span className="champion-icon" aria-hidden={failed ? true : undefined}>
      {failed ? (
        <span className="champion-icon__fallback">{fallback}</span>
      ) : (
        <img
          alt={`${championName} icon`}
          decoding="async"
          height="32"
          loading="lazy"
          onError={() => setFailed(true)}
          src={`https://cdn.communitydragon.org/latest/champion/${championId}/square`}
          width="32"
        />
      )}
    </span>
  );
}
