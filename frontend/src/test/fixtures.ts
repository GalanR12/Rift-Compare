import type { ComparisonResponse } from "../types/comparison";

const emptyAverages = {
  kills: 7.2,
  deaths: 4.1,
  assists: 6.8,
  kda: 3.41,
  killParticipation: 62.5,
  goldPerMinute: 412.1,
  damagePerMinute: 721.4,
  visionPerMinute: 0.8,
  csPerMinute: 7.5,
  controlWardsPerGame: 1.2,
  healingToTeammatesPerMinute: 0,
  epicObjectivesPerGame: 0.8,
  gameDurationSeconds: 1840,
};

export function comparisonFixture(): ComparisonResponse {
  return {
    generatedAt: "2026-11-24T20:00:00Z",
    request: {
      queueId: 420,
      queueName: "Ranked Solo/Duo",
      matchCountRequested: 20,
    },
    players: [
      {
        puuid: "one",
        riotId: "ExampleOne#EUW",
        platform: "euw1",
        continent: "europe",
        lastSyncedAt: "2026-11-24T19:59:00Z",
        summary: {
          sampleSize: 4,
          winRate: 75,
          kda: 3.41,
          averages: emptyAverages,
          roleDistribution: [
            { role: "ADC", label: "ADC", games: 4, pickShare: 100 },
          ],
          championPool: {
            eligibleMatches: 4,
            uniqueChampions: 2,
            topThreePickShare: 100,
            champions: [
              {
                championId: 145,
                championName: "Kai'Sa",
                games: 3,
                pickShare: 75,
                winRate: 66.7,
              },
              {
                championId: 22,
                championName: "Ashe",
                games: 1,
                pickShare: 25,
                winRate: 100,
              },
            ],
          },
        },
      },
      {
        puuid: "two",
        riotId: "ExampleTwo#EUW",
        platform: "euw1",
        continent: "europe",
        lastSyncedAt: "2026-11-24T19:59:00Z",
        summary: {
          sampleSize: 5,
          winRate: 60,
          kda: 2.9,
          averages: {
            ...emptyAverages,
            assists: 7.4,
            goldPerMinute: 405.8,
            damagePerMinute: 688.1,
          },
          roleDistribution: [
            { role: "ADC", label: "ADC", games: 5, pickShare: 100 },
          ],
          championPool: {
            eligibleMatches: 5,
            uniqueChampions: 1,
            topThreePickShare: 100,
            champions: [
              {
                championId: 22,
                championName: "Ashe",
                games: 5,
                pickShare: 100,
                winRate: 60,
              },
            ],
          },
        },
      },
    ],
    sameRoleComparisons: [
      {
        role: "ADC",
        label: "ADC vs ADC",
        lowSample: true,
        players: [
          {
            sampleSize: 4,
            summary: {
              sampleSize: 4,
              winRate: 75,
              kda: 3.41,
              averages: emptyAverages,
              roleDistribution: [],
              championPool: {
                eligibleMatches: 4,
                uniqueChampions: 2,
                topThreePickShare: 100,
                champions: [],
              },
            },
            primaryMetrics: {
              csPerMinute: 7.5,
              goldPerMinute: 412.1,
              damagePerMinute: 721.4,
              deaths: 4.1,
              kda: 3.41,
            },
            primaryMetricLabels: {
              csPerMinute: "CS / min",
              goldPerMinute: "Gold / min",
              damagePerMinute: "Damage / min",
              deaths: "Deaths",
              kda: "KDA",
            },
          },
          {
            sampleSize: 5,
            summary: {
              sampleSize: 5,
              winRate: 60,
              kda: 2.9,
              averages: emptyAverages,
              roleDistribution: [],
              championPool: {
                eligibleMatches: 5,
                uniqueChampions: 1,
                topThreePickShare: 100,
                champions: [],
              },
            },
            primaryMetrics: {
              csPerMinute: 7.2,
              goldPerMinute: 405.8,
              damagePerMinute: 688.1,
              deaths: 4.4,
              kda: 2.9,
            },
            primaryMetricLabels: {
              csPerMinute: "CS / min",
              goldPerMinute: "Gold / min",
              damagePerMinute: "Damage / min",
              deaths: "Deaths",
              kda: "KDA",
            },
          },
        ],
      },
    ],
    unavailableSameRoleComparisons: [],
    sharedMatches: [
      {
        matchId: "EUW1_123",
        startedAt: "2026-11-23T20:00:00Z",
        gameVersion: "15.22.1.1",
        durationSeconds: 1900,
        win: true,
        teamId: 100,
        players: [
          {
            puuid: "one",
            championId: 145,
            championName: "Kai'Sa",
            role: "ADC",
            roleLabel: "ADC",
            win: true,
            kills: 12,
            deaths: 3,
            assists: 8,
            goldEarned: 16000,
            damageToChampions: 32000,
            visionScore: 19,
            cs: 238,
            killParticipation: 66.7,
            impactRating: 78.4,
            impactBreakdown: {
              killParticipation: 100,
              damageShare: 85,
              goldShare: 72,
              visionShare: 28,
              survival: 76,
            },
          },
          {
            puuid: "two",
            championId: 22,
            championName: "Ashe",
            role: "SUPPORT",
            roleLabel: "Support",
            win: true,
            kills: 7,
            deaths: 5,
            assists: 6,
            goldEarned: 13500,
            damageToChampions: 26000,
            visionScore: 26,
            cs: 42,
            killParticipation: 54.2,
            impactRating: 64.8,
            impactBreakdown: {
              killParticipation: 81,
              damageShare: 69,
              goldShare: 61,
              visionShare: 95,
              survival: 62,
            },
          },
        ],
      },
    ],
    warnings: [
      {
        code: "low_sample_adc",
        severity: "warning",
        message: "ADC comparison includes fewer than 10 matches for at least one player.",
      },
    ],
    methodology: {
      roleSource: "teamPosition, then individualPosition only as a fallback",
      lowSampleThreshold: 3,
      normalSampleThreshold: 10,
      pickShareDenominator: "eligible matches for the selected queue and sample",
      sharedMatchDefinition:
        "Matches where both selected players participated on the same team.",
      impactRatingMethodology:
        "Role-weighted 0-100 co-op score. This is not an official Riot rating.",
    },
  };
}
