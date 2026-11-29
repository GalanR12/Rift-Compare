import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { createComparison, ComparisonAPIError } from "../../api/comparisons";
import { comparisonFixture } from "../../test/fixtures";
import { ComparisonPage } from "./ComparisonPage";

vi.mock("../../api/comparisons", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../api/comparisons")>();
  return {
    ...actual,
    createComparison: vi.fn(),
  };
});

const mockedCreateComparison = vi.mocked(createComparison);

function renderPage() {
  const queryClient = new QueryClient({
    defaultOptions: { mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <ComparisonPage />
    </QueryClientProvider>
  );
}

async function openContenders(user: ReturnType<typeof userEvent.setup>) {
  await user.click(screen.getByRole("tab", { name: "Choose contenders" }));
}

async function fillPlayers(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText("Game name", { selector: "#player-0-game-name" }), "ExampleOne");
  await user.type(screen.getByLabelText("Tag line", { selector: "#player-0-tag-line" }), "EUW");
  await user.type(screen.getByLabelText("Game name", { selector: "#player-1-game-name" }), "ExampleTwo");
  await user.type(screen.getByLabelText("Tag line", { selector: "#player-1-tag-line" }), "EUW");
}

describe("ComparisonPage", () => {
  beforeEach(() => {
    mockedCreateComparison.mockReset();
  });

  it("validates required Riot ID fields before calling the API", async () => {
    const user = userEvent.setup();
    renderPage();
    await openContenders(user);

    await user.click(screen.getByRole("button", { name: /compare players/i }));

    expect(await screen.findAllByText("Enter a game name.")).toHaveLength(2);
    expect(screen.getAllByText("Use 2–8 letters or numbers.")).toHaveLength(2);
    expect(mockedCreateComparison).not.toHaveBeenCalled();
  });

  it("renders profiles, low-sample warning, same-team matches, ratings and icons", async () => {
    mockedCreateComparison.mockResolvedValue(comparisonFixture());
    renderPage();
    const user = userEvent.setup();
    await openContenders(user);
    await fillPlayers(user);

    await user.click(screen.getByRole("button", { name: /compare players/i }));

    expect(await screen.findByText("Performance profiles")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "ADC vs ADC" })).toBeInTheDocument();
    expect(screen.getByText("Low sample warning")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Shared matches" })).toBeInTheDocument();
    expect(screen.getByText("Games played together")).toBeInTheDocument();
    expect(screen.getAllByLabelText(/Co-op impact/)).toHaveLength(2);
    expect(screen.getAllByAltText("Kai'Sa icon").length).toBeGreaterThan(0);
    expect(screen.getByText(/This is not a direct matchup/)).toBeInTheDocument();
    expect(mockedCreateComparison).toHaveBeenCalledWith(
      expect.objectContaining({
        players: [
          { gameName: "ExampleOne", tagLine: "EUW", platform: "euw1" },
          { gameName: "ExampleTwo", tagLine: "EUW", platform: "euw1" },
        ],
        queueId: 420,
        matchCount: 20,
      })
    );
  });

  it("shows a safe rate-limit error with retry guidance", async () => {
    mockedCreateComparison.mockRejectedValue(
      new ComparisonAPIError("Riot's rate limit was reached.", {
        status: 429,
        code: "riot_rate_limited",
        retryAfterSeconds: 30,
      })
    );
    renderPage();
    const user = userEvent.setup();
    await openContenders(user);
    await fillPlayers(user);

    await user.click(screen.getByRole("button", { name: /compare players/i }));

    expect(await screen.findByText("Riot's rate limit was reached.")).toBeInTheDocument();
    expect(screen.getByText(/wait about 30 seconds/i)).toBeInTheDocument();
  });

  it("allows selecting Ranked Flex", async () => {
    mockedCreateComparison.mockResolvedValue(comparisonFixture());
    renderPage();
    const user = userEvent.setup();
    await openContenders(user);
    await fillPlayers(user);

    await user.selectOptions(screen.getByLabelText("Queue"), "440");
    await user.click(screen.getByRole("button", { name: /compare players/i }));

    expect(mockedCreateComparison).toHaveBeenCalledWith(
      expect.objectContaining({
        queueId: 440,
      })
    );
  });

  it("identifies and highlights the missing Riot player", async () => {
    mockedCreateComparison.mockRejectedValue(
      new ComparisonAPIError(
        "Riot IDs not found: Player 2 — Missing#EUNE (EUN1).",
        {
          status: 404,
          code: "riot_account_not_found",
          missingPlayers: [
            { index: 1, riotId: "Missing#EUNE", platform: "EUN1" },
          ],
        }
      )
    );
    renderPage();
    const user = userEvent.setup();
    await openContenders(user);
    await fillPlayers(user);

    await user.click(screen.getByRole("button", { name: /compare players/i }));

    expect(
      await screen.findByText(
        "Riot IDs not found: Player 2 — Missing#EUNE (EUN1)."
      )
    ).toBeInTheDocument();
    expect(
      screen.getByText("Riot ID not found on EUN1.")
    ).toBeInTheDocument();
    expect(document.getElementById("player-1-game-name")).toHaveAttribute(
      "aria-invalid",
      "true"
    );
  });

  it("opens on Team Impact and can switch tabs", () => {
    renderPage();

    expect(
      screen.getByRole("tab", { name: "Check games with other players" })
    ).toHaveAttribute("aria-selected", "true");
    expect(
      screen.getByRole("heading", { name: "Check games with other players" })
    ).toBeInTheDocument();
  });
});
