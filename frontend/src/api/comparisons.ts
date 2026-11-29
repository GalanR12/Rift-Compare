import type {
  APIErrorPayload,
  ComparisonRequest,
  ComparisonResponse,
  MissingPlayer,
} from "../types/comparison";

export class ComparisonAPIError extends Error {
  readonly code: string;
  readonly missingPlayers: MissingPlayer[];
  readonly retryAfterSeconds: number | null;
  readonly status: number;

  constructor(
    message: string,
    options: {
      code?: string;
      missingPlayers?: MissingPlayer[];
      retryAfterSeconds?: number | null;
      status: number;
    }
  ) {
    super(message);
    this.name = "ComparisonAPIError";
    this.code = options.code ?? "comparison_failed";
    this.missingPlayers = options.missingPlayers ?? [];
    this.retryAfterSeconds = options.retryAfterSeconds ?? null;
    this.status = options.status;
  }
}

export async function createComparison(
  request: ComparisonRequest,
  signal?: AbortSignal
): Promise<ComparisonResponse> {
  let response: Response;
  try {
    response = await fetch("/api/comparisons/", {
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
      "The comparison service could not be reached. Check that Django is running.",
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
    const message =
      payload?.error?.message ??
      payload?.detail ??
      "The comparison could not be completed.";
    throw new ComparisonAPIError(message, {
      status: response.status,
      code: payload?.error?.code,
      missingPlayers: payload?.error?.missingPlayers ?? [],
      retryAfterSeconds: payload?.error?.retryAfterSeconds ?? null,
    });
  }

  return (await response.json()) as ComparisonResponse;
}
