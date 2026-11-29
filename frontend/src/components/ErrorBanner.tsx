interface ErrorBannerProps {
  message: string;
  code?: string;
  retryAfterSeconds?: number | null;
}

export function ErrorBanner({
  code,
  message,
  retryAfterSeconds,
}: ErrorBannerProps) {
  return (
    <div className="error-banner" role="alert">
      <span className="error-banner__mark" aria-hidden="true">
        !
      </span>
      <div>
        <strong>
          {code === "riot_account_not_found"
            ? "Riot ID not found"
            : "Comparison unavailable"}
        </strong>
        <p>{message}</p>
        {code === "riot_rate_limited" && retryAfterSeconds ? (
          <p className="error-banner__hint">
            Riot asks you to wait about {retryAfterSeconds} seconds.
          </p>
        ) : null}
      </div>
    </div>
  );
}
