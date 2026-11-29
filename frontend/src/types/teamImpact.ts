import type { PlayerInput, QueueId, Role } from "./comparison";

export interface TeamImpactRequest {
  player: PlayerInput;
  queueId: QueueId;
  matchCount: 10 | 20 | 50;
}

export interface ImpactFactor {
  key: string;
  label: string;
  value: number;
  weight: number;
  contribution: number;
}

export interface TeamImpactPlayer {
  puuid: string;
  riotId: string;
  championId: number;
  championName: string;
  role: Role;
  roleLabel: string;
  teamId: number;
  kills: number;
  deaths: number;
  assists: number;
  kda: number;
  killParticipation: number | null;
  goldEarned: number;
  goldPerMinute: number;
  damageToChampions: number;
  cs: number;
  visionScore: number;
  controlWardsPurchased: number;
  healingToTeammates: number;
  shieldingToTeammates: number;
  ccTimeSeconds: number;
  epicObjectives: number;
  objectiveParticipationPoints: number;
  turretTakedowns: number;
  inhibitorTakedowns: number;
  teamObjectivesSecured: number;
  objectivesStolen: number;
  impactScore: number;
  teamRank: number;
  rankLabel: "MVP" | "2nd" | "3rd" | "4th" | "TROLL XD";
  strengths: ImpactFactor[];
  weaknesses: ImpactFactor[];
  riotGrade: null;
}

export interface TeamImpactGame {
  matchId: string;
  startedAt: string;
  gameVersion: string;
  durationSeconds: number;
  win: boolean;
  timelineAvailable: boolean;
  players: TeamImpactPlayer[];
}

export interface TeammateSummary {
  puuid: string;
  riotId: string;
  gamesTogether: number;
  wins: number;
  winRate: number;
  averageTeamRank: number;
  averageImpactScore: number;
  mvpCount: number;
  trollCount: number;
}

export interface TeamImpactResponse {
  generatedAt: string;
  request: {
    queueId: QueueId;
    queueName: string;
    matchCountRequested: number;
  };
  player: {
    puuid: string;
    riotId: string;
    platform: string;
  };
  games: TeamImpactGame[];
  teammateSummary: TeammateSummary[];
  methodology: {
    ranking: string;
    impactScore: string;
    riotGrade: string;
    minimumDurationSeconds: number;
  };
}
