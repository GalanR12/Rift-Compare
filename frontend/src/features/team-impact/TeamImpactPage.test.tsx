import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { createTeamImpact } from "../../api/teamImpact";
import type { TeamImpactPlayer, TeamImpactResponse } from "../../types/teamImpact";
import { TeamImpactPage } from "./TeamImpactPage";

vi.mock("../../api/teamImpact", () => ({
  createTeamImpact: vi.fn(),
}));

const mockedCreateTeamImpact = vi.mocked(createTeamImpact);

function teammate(
  puuid: string,
  riotId: string,
  championName: string,
  role: TeamImpactPlayer["role"],
  rankLabel: TeamImpactPlayer["rankLabel"],
  teamRank: number,
  impactScore: number
): TeamImpactPlayer {
  return {
    puuid,
    riotId,
    championId: 100 + teamRank,
    championName,
    role,
    roleLabel: role === "SUPPORT" ? "Support" : role,
    teamId: 100,
    kills: 5,
    deaths: teamRank,
    assists: 8,
    kda: 4,
    killParticipation: 62.5,
    goldEarned: 12000,
    goldPerMinute: 400,
    damageToChampions: 22000,
    cs: 180,
    visionScore: 25,
    controlWardsPurchased: 3,
    healingToTeammates: 1000,
    shieldingToTeammates: 1500,
    ccTimeSeconds: 45,
    epicObjectives: 1,
    objectiveParticipationPoints: 4.2,
    turretTakedowns: 2,
    inhibitorTakedowns: 1,
    teamObjectivesSecured: role === "JUNGLE" ? 6 : 0,
    objectivesStolen: 0,
    impactScore,
    teamRank,
    rankLabel,
    strengths: [
      {
        key: "visionShare",
        label: "Vision share",
        value: 80,
        weight: 0.2,
        contribution: 16,
      },
    ],
    weaknesses: [
      {
        key: "survival",
        label: "Survival",
        value: 40,
        weight: 0.15,
        contribution: 6,
      },
    ],
    riotGrade: null,
  };
}

function impactFixture(): TeamImpactResponse {
  return {
    generatedAt: "2026-11-29T21:00:00Z",
    request: {
      queueId: 420,
      queueName: "Ranked Solo/Duo",
      matchCountRequested: 20,
    },
    player: {
      puuid: "one",
      riotId: "ExampleOne#EUW",
      platform: "euw1",
    },
    games: [
      {
        matchId: "EUW1_1",
        startedAt: "2026-11-29T20:00:00Z",
        gameVersion: "15.23.1.1",
        durationSeconds: 1800,
        win: true,
        timelineAvailable: true,
        players: [
          teammate("one", "ExampleOne#EUW", "Ahri", "MID", "MVP", 1, 86.4),
          teammate("two", "ExampleTwo#EUW", "Jinx", "ADC", "2nd", 2, 72.1),
          teammate("three", "ExampleThree#EUW", "Nautilus", "SUPPORT", "3rd", 3, 68.3),
          teammate("four", "ExampleFour#EUW", "Vi", "JUNGLE", "4th", 4, 51.7),
          teammate("five", "ExampleFive#EUW", "Garen", "TOP", "TROLL XD", 5, 39.4),
        ],
      },
    ],
    teammateSummary: [
      {
        puuid: "two",
        riotId: "ExampleTwo#EUW",
        gamesTogether: 1,
        wins: 1,
        winRate: 100,
        averageTeamRank: 2,
        averageImpactScore: 72.1,
        mvpCount: 0,
        trollCount: 0,
      },
    ],
    methodology: {
      ranking: "MVP, 2nd, 3rd, 4th, TROLL XD",
      impactScore: "Role-weighted score.",
      riotGrade: "Unavailable through Match-V5.",
      minimumDurationSeconds: 300,
    },
  };
}

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <TeamImpactPage />
    </QueryClientProvider>
  );
}

describe("TeamImpactPage", () => {
  beforeEach(() => {
    mockedCreateTeamImpact.mockReset();
  });

  it("ranks all five players with the requested playful labels", async () => {
    mockedCreateTeamImpact.mockResolvedValue(impactFixture());
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByLabelText("Game name"), "ExampleOne");
    await user.type(screen.getByLabelText("Tag line"), "EUW");
    await user.click(screen.getByRole("button", { name: "Check games" }));

    expect((await screen.findAllByText("MVP")).length).toBeGreaterThan(0);
    expect(screen.getAllByText("2nd").length).toBeGreaterThan(0);
    expect(screen.getAllByText("3rd").length).toBeGreaterThan(0);
    expect(screen.getAllByText("4th").length).toBeGreaterThan(0);
    expect(screen.getAllByText("TROLL XD").length).toBeGreaterThan(0);
    expect(screen.getAllByText("ExampleFive#EUW").length).toBeGreaterThan(0);
    expect(screen.getAllByAltText(/icon/).length).toBeGreaterThan(0);
  });

  it("shows the teammate aggregate table", async () => {
    mockedCreateTeamImpact.mockResolvedValue(impactFixture());
    const user = userEvent.setup();
    renderPage();

    await user.type(screen.getByLabelText("Game name"), "ExampleOne");
    await user.type(screen.getByLabelText("Tag line"), "EUW");
    await user.click(screen.getByRole("button", { name: "Check games" }));

    expect(await screen.findByText("Teammate summary")).toBeInTheDocument();
    expect(screen.getAllByText("ExampleTwo#EUW").length).toBeGreaterThan(0);
    expect(screen.getAllByText("100.0%").length).toBeGreaterThan(0);
  });
});
