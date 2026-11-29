import type { APIErrorPayload } from "../types/comparison";
import type {
  TeamImpactRequest,
  TeamImpactResponse,
} from "../types/teamImpact";
import { ComparisonAPIError } from "./comparisons";

export async function createTeamImpact(
  request: TeamImpactRequest,
  signal?: AbortSignal
): Promise<TeamImpactResponse> {
  let response: Response;
  try {
    response = await fetch("/api/team-impact/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify(request),
      signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    throw new ComparisonAPIError(
      "The Team Impact service could not be reached. Check that Django is running.",
      { status: 0, code: "network_error" }
    );
  }

  if (!response.ok) {
    let payload: APIErrorPayload | null = null;
    try {
      payload = (await response.json()) as APIErrorPayload;
    } catch {
      payload = null;
    }
    throw new ComparisonAPIError(
      payload?.error?.message ??
        payload?.detail ??
        "The Team Impact analysis could not be completed.",
      {
        status: response.status,
        code: payload?.error?.code,
        missingPlayers: payload?.error?.missingPlayers ?? [],
        retryAfterSeconds: payload?.error?.retryAfterSeconds ?? null,
      }
    );
  }

  return (await response.json()) as TeamImpactResponse;
}
