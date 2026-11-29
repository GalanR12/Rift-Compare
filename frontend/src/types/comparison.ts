export type Role = "TOP" | "JUNGLE" | "MID" | "ADC" | "SUPPORT" | "UNKNOWN";
export type QueueId = 420 | 440;

export interface PlayerInput {
  gameName: string;
  tagLine: string;
  platform: string;
}

export interface ComparisonRequest {
  players: PlayerInput[];
  queueId: QueueId;
  matchCount: 10 | 20 | 50;
}

export interface MetricAverages {
  kills: number | null;
  deaths: number | null;
  assists: number | null;
  kda: number | null;
  killParticipation: number | null;
  goldPerMinute: number | null;
  damagePerMinute: number | null;
  visionPerMinute: number | null;
  csPerMinute: number | null;
  controlWardsPerGame: number | null;
  healingToTeammatesPerMinute: number | null;
  epicObjectivesPerGame: number | null;
  gameDurationSeconds: number | null;
}

export type MetricKey = keyof MetricAverages;

export interface Champion {
  championId: number;
  championName: string;
  games: number;
  pickShare: number | null;
  winRate: number;
}

export interface ChampionPool {
  eligibleMatches: number;
  uniqueChampions: number;
  topThreePickShare: number | null;
  champions: Champion[];
}

export interface RoleDistributionEntry {
  role: Role;
  label: string;
  games: number;
  pickShare: number;
}

export interface PlayerSummary {
  sampleSize: number;
  winRate: number | null;
  kda: number | null;
  averages: MetricAverages;
  roleDistribution: RoleDistributionEntry[];
  championPool: ChampionPool;
}

export interface PlayerProfile {
  puuid: string;
  riotId: string;
  platform: string;
  continent: string;
  lastSyncedAt: string;
  summary: PlayerSummary;
}

export interface ComparisonPlayerSide {
  sampleSize: number;
  summary: PlayerSummary;
  primaryMetrics: Partial<Record<MetricKey, number | null>>;
  primaryMetricLabels: Partial<Record<MetricKey, string>>;
}

export interface SameRoleComparison {
  role: Role;
  label: string;
  lowSample: boolean;
  players: [ComparisonPlayerSide, ComparisonPlayerSide];
}

export interface UnavailableRoleComparison {
  role: Role | null;
  label: string;
  sampleSizes: number[];
  reason: string;
}

export interface ImpactBreakdown {
  killParticipation: number;
  damageShare: number;
  goldShare: number;
  visionShare: number;
  survival: number;
}

export interface SharedPlayer {
  puuid: string;
  championId: number;
  championName: string;
  role: Role;
  roleLabel: string;
  win: boolean;
  kills: number;
  deaths: number;
  assists: number;
  goldEarned: number;
  damageToChampions: number;
  visionScore: number;
  cs: number;
  killParticipation: number | null;
  impactRating: number;
  impactBreakdown: ImpactBreakdown;
}

export interface SharedMatch {
  matchId: string;
  startedAt: string;
  gameVersion: string;
  durationSeconds: number;
  win: boolean;
  teamId: number;
  players: [SharedPlayer, SharedPlayer];
}

export interface ComparisonWarning {
  code: string;
  severity: "info" | "warning";
  message: string;
}

export interface ComparisonResponse {
  generatedAt: string;
  request: {
    queueId: number;
    queueName: string;
    matchCountRequested: number;
  };
  players: [PlayerProfile, PlayerProfile];
  sameRoleComparisons: SameRoleComparison[];
  unavailableSameRoleComparisons: UnavailableRoleComparison[];
  sharedMatches: SharedMatch[];
  warnings: ComparisonWarning[];
  methodology: {
    roleSource: string;
    lowSampleThreshold: number;
    normalSampleThreshold: number;
    pickShareDenominator: string;
    sharedMatchDefinition: string;
    impactRatingMethodology: string;
  };
}

export interface APIErrorPayload {
  error?: {
    code?: string;
    message?: string;
    missingPlayers?: MissingPlayer[];
    retryAfterSeconds?: number | null;
  };
  detail?: string;
}

export interface MissingPlayer {
  index: number;
  riotId: string;
  platform: string;
}
