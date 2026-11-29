# Rift Compare: Project Proposal

**Status:** Draft  
**Project type:** League of Legends player comparison application  
**Stack:** React + TypeScript frontend, Django + Python backend, SQLite
database

## 1. Product Goal

Rift Compare lets a user enter two Riot IDs in the `gameName#tagLine` format,
select their region, and compare their recent League of Legends performance.

The application focuses on role-aware comparisons:

- ADC versus ADC
- Support versus Support
- Top versus Top
- Jungle versus Jungle
- Mid versus Mid

The initial release should compare independent match histories. When both
players appear together on the same team, the application can additionally show
that co-op match and compare each player's contribution.

## 2. Problem and Value

League of Legends statistics are available through the Riot API, but comparing
two players requires several steps:

1. Resolving each Riot ID to an account.
2. Selecting relevant recent matches.
3. Fetching each match and its participant statistics.
4. Determining the role each player actually played.
5. Calculating comparable aggregates.
6. Accounting for the different expectations of each role.

The application performs these steps automatically and presents a clear,
side-by-side comparison.

## 3. Important Terminology

### Same role, not same lane

ADC and Support share the bottom lane but perform different roles. The Riot API
provides a `teamPosition` field that identifies the role a participant most
likely played. Riot recommends using `teamPosition` rather than
`individualPosition` for role classification.

The application should therefore use **same-role comparison** in its internal
and explanatory language, while displaying user-friendly labels such as
`ADC vs ADC` and `Support vs Support`.

### Role comparison versus shared matches

The application has two distinct comparison types:

- **Role comparison:** The players have separate matches in the same role. The
  application compares their aggregate statistics.
- **Shared match:** Both players appear on the same team in the same match. The
  application shows their roles and contribution from that exact co-op game.

A role comparison does not prove that one player directly outperformed the
other. Their matches may contain different teammates, opponents, patches, and
game states. The UI must communicate this limitation.

## 4. Scope of the MVP

### Inputs

- First player's game name and tag line.
- Second player's game name and tag line.
- Platform, defaulting to `EUW1`.
- Queue selector with Ranked Solo/Duo (`420`) and Ranked Flex (`440`).
- Sample size of 10, 20, or 50 recent matches.

### Player summary

For each player, show:

- Games analysed.
- Overall win rate.
- Average KDA.
- Average kills, deaths, and assists.
- Average kill participation.
- Average gold earned per minute.
- Average damage to champions per minute.
- Average vision score per minute.
- Average deaths.
- Average game duration.
- Role distribution.
- Data freshness.

### Champion pool

The application should define champion pool metrics explicitly:

```text
Champion pick share =
  matches played on champion / eligible matches * 100
```

Display:

- Number of unique champions.
- Games played by champion.
- Champion pick share.
- Win rate by champion.
- Top three champions by games played.
- Combined pick share of the top three champions.
- Champion pool for each role.

Champion Mastery data may be displayed as an additional section, but it must be
kept separate from recent-match statistics. Mastery points measure historical
champion experience; they do not measure the champion's recent pick rate or
performance.

### Same-role comparison

For each role available to both players, show:

- Number of matches in the comparison.
- Win rate for each player.
- Side-by-side performance metrics.
- Champion-pool differences.
- A low-sample warning when appropriate.

Role-specific metrics should receive additional emphasis:

| Role | Primary metrics |
| --- | --- |
| ADC | CS/min, gold/min, damage/min, deaths, KDA |
| Support | Assists, kill participation, vision/min, control wards, healing/shielding |
| Top | CS/min, gold/min, damage/min, deaths, KDA |
| Jungle | Kill participation, objective participation, gold/min, vision/min |
| Mid | CS/min, gold/min, damage/min, deaths, KDA |

If the players do not have a shared role with enough samples, show both player
profiles separately and explain that a valid same-role comparison is not
available.

Recommended confidence rules:

- Fewer than 3 matches: no aggregate comparison.
- 3 to 9 matches: show the comparison with a low-sample warning.
- 10 or more matches: show a normal comparison.

### Shared team matches

Find matches where both selected PUUIDs occur on the same team.

For each shared match, show:

- Match date and patch.
- Queue.
- Each player's champion and role.
- Result.
- KDA.
- Gold.
- Damage to champions.
- Vision score.
- Other relevant role metrics.
- A role-aware co-op impact rating from 0 to 100.

The impact rating is a transparent heuristic built from kill participation,
damage share, gold share, vision share, and survival relative to the rest of
the team. It is not an official Riot rating and must not be presented as one.

Shared team matches should be displayed separately from aggregate same-role
statistics.

### Team Impact ranking

The application provides a separate Team Impact mode for one player.

Inputs:

- one Riot ID,
- platform,
- ranked queue,
- sample size.

For every selected game, analyse all five players on the selected player's
team and rank them:

```text
MVP
2nd
3rd
4th
TROLL XD
```

`TROLL XD` is the requested playful label for the lowest Impact Score in that
team. It does not imply intentional trolling and has no explanatory disclaimer
in the UI.

The per-match Impact Score is role-weighted and normalized relative to the
selected team. Missing metrics are excluded and the remaining metric weights
are normalized back to 100%.

| Role | KP | Damage | Gold | Vision | CS | Objective participation | Team objectives secured | Utility | Survival |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Top | 25% | 25% | 10% | 10% | 10% | 15% | 0% | 0% | 5% |
| Jungle | 25% | 20% | 10% | 15% | 5% | 15% | 5% | 0% | 5% |
| Mid | 25% | 25% | 10% | 10% | 10% | 15% | 0% | 0% | 5% |
| ADC | 25% | 30% | 10% | 5% | 10% | 15% | 0% | 0% | 5% |
| Support | 30% | 5% | 5% | 30% | 0% | 15% | 0% | 10% | 5% |

Support utility consists of healing plus shielding (60% of the utility
component) and crowd control (40%). Wards are not scored separately because
Riot vision score already includes ward placement, destruction, and vision
provided.

Objective participation is derived from Match Timeline events and includes
Baron, Dragons, Rift Herald, Void Grubs, Atakhan, towers, and inhibitors.
Killer and assisting participants receive the same base objective credit.
Jungle receives a separate elite objective finish metric for last hits, without
replacing the shared participation credit.

The score is relative to the selected team and is not a universal player
rating. A summary across the sample may include games together, wins, average
team rank, MVP count, TROLL XD count, average Impact Score, and average
placement for each teammate.

## 5. Explicit Non-Goals for the MVP

The first release will not:

- Compare players using an arbitrary single-number "skill score."
- Claim that one player is globally better.
- Treat ADC and Support as separate lanes.
- Mix matches from unrelated queues; every comparison uses one explicitly
  selected ranked queue.
- Fetch live in-game data.
- Calculate early lane gold, XP, or CS differences.
- Use live Riot API calls in automated tests.
- Guarantee complete match history.
- Expose the Riot API key to the frontend.

Early laning statistics require Match Timeline processing and should be added
after the initial application is stable.

## 6. API Integration

### Account resolution

Use Riot Account-V1:

```http
GET /riot/account/v1/accounts/by-riot-id/{gameName}/{tagLine}
```

Request this through a continental routing group such as `europe`,
`americas`, `asia`, or `sea`.

Store the returned PUUID as the stable player identifier.

### Recent matches

Use Riot Match-V5:

```http
GET /lol/match/v5/matches/by-puuid/{puuid}/ids
```

Supported query parameters include:

- `startTime`
- `endTime`
- `queue`
- `type`
- `start`
- `count`

The MVP should request recent matches for the selected ranked queue:

- Ranked Solo/Duo: `420`
- Ranked Flex: `440`

Riot currently allows a maximum `count` of 100 for this endpoint.

### Match details

For each match ID:

```http
GET /lol/match/v5/matches/{matchId}
```

Extract the participants matching each player's PUUID.

Relevant participant fields include:

- `puuid`
- `championId`
- `championName`
- `teamId`
- `teamPosition`
- `individualPosition`
- `win`
- `kills`
- `deaths`
- `assists`
- `goldEarned`
- `totalDamageDealtToChampions`
- `totalMinionsKilled`
- `neutralMinionsKilled`
- `visionScore`
- `wardsPlaced`
- `wardsKilled`
- `detectorWardsPlaced`
- `totalHeal`
- `totalHealsOnTeammates`

Use `teamPosition` as the primary role source. Fall back to
`individualPosition` only when `teamPosition` is empty or unrecognized.

### Champion data

Use Riot Data Dragon data to map champion IDs and names to display assets such
as champion portraits.

Data Dragon assets should be cached locally when practical.

## 7. Rate-Limit and Caching Strategy

Match details require one request per unique match. The backend must avoid
requesting the same match more than once.

Recommended approach:

1. Fetch match ID lists for both players.
2. Create a unique set of match IDs.
3. Check the local database for previously stored matches.
4. Fetch only missing match details.
5. Limit Riot API concurrency.
6. Cache successful match details.
7. Retry temporary failures with bounded exponential backoff.
8. Handle `429 Rate Limit Exceeded` without immediately retrying.

Do not store or display detailed Riot error responses that may contain
authentication information.

The official Riot endpoint references are:

- [Account-V1](https://developer.riotgames.com/apis#account-v1)
- [Match-V5 match IDs](https://developer.riotgames.com/apis#match-v5/GET_getMatchIdsByPUUID)
- [Match-V5 match details](https://developer.riotgames.com/apis#match-v5/GET_getMatch)
- [Champion Mastery V4](https://developer.riotgames.com/apis#champion-mastery-v4/GET_getAllChampionMasteriesByPUUID)

## 8. Proposed Architecture

```text
subagenci/
|-- backend/
|   |-- manage.py
|   |-- config/
|   |-- players/
|   |-- matches/
|   |-- analytics/
|   `-- integrations/
|       `-- riot/
|-- frontend/
|   |-- src/
|   |   |-- api/
|   |   |-- components/
|   |   |-- features/
|   |   |   `-- comparison/
|   |   `-- types/
|   `-- package.json
|-- AGENTS.md
|-- PROJECT_PROPOSAL.md
`-- .env.example
```

### Frontend

- React
- TypeScript
- Vite
- TanStack Query for server-state fetching
- Recharts or a similar charting library
- Vitest and React Testing Library

### Backend

- Django
- Django REST Framework
- Python virtual environment
- pytest and pytest-django

### Database

- SQLite for local development
- Django migrations for schema management

If the application becomes multi-user and production-hosted, database choice
should be reviewed again. PostgreSQL is likely a better production option.

## 9. Proposed Data Model

### Player

```text
Player
- puuid
- game_name
- tag_line
- platform
- continental_region
- last_synced_at
```

### Match

```text
Match
- match_id
- platform
- queue_id
- game_version
- started_at
- duration_seconds
```

### PlayerMatch

```text
PlayerMatch
- player
- match
- champion_id
- champion_name
- team_id
- team_position
- individual_position
- win
- kills
- deaths
- assists
- gold_earned
- damage_to_champions
- total_minions_killed
- neutral_minions_killed
- vision_score
- wards_placed
- wards_killed
- control_wards_purchased
- healing
- healing_to_teammates
```

Raw Riot payloads may be stored in a JSON field when they are needed for
debugging or future reprocessing. Application behavior should depend on
normalized fields rather than directly reading arbitrary stored JSON.

## 10. Proposed Comparison API

### Request

```http
POST /api/comparisons/
Content-Type: application/json
```

```json
{
  "players": [
    {
      "gameName": "ExampleOne",
      "tagLine": "EUW",
      "platform": "euw1"
    },
    {
      "gameName": "ExampleTwo",
      "tagLine": "EUW",
      "platform": "euw1"
    }
  ],
  "queueId": 420,
  "matchCount": 20
}
```

### Response sections

- Request metadata.
- Data freshness.
- Player summaries.
- Role distributions.
- Champion pools.
- Shared-role comparisons.
- Shared same-team matches.
- Warnings and partial-data indicators.

The response should include explicit sample sizes with every aggregate. A
comparison without its sample size is not sufficiently informative.

### Team Impact API

```http
POST /api/team-impact/
Content-Type: application/json
```

```json
{
  "player": {
    "gameName": "ExampleOne",
    "tagLine": "EUW",
    "platform": "euw1"
  },
  "queueId": 420,
  "matchCount": 20
}
```

The response includes:

- selected player,
- eligible games,
- all five teammates for each game,
- role-weighted Impact Score and score components,
- best and weakest scoring factors,
- team rank and rank label,
- aggregate teammate summary,
- methodology and the unavailable Riot grade explanation.

## 11. User Interface

### Main tabs

- Check games with other players
- Choose contenders

### Check games with other players

- One Riot ID, platform, queue, and sample-size inputs.
- Match selector.
- Five-player team ranking.
- Per-player stats and Impact Score.
- Teammate summary across the selected sample.
- Champion icons.

### Choose contenders

- Two Riot ID inputs.
- Separate game-name and tag-line fields.
- Region selectors.
- Queue selector.
- Sample-size selector.
- Inline validation.
- Loading, empty, and API-error states.

### Comparison page

- Two player summary cards.
- Shared-role selector.
- Side-by-side metric rows.
- Win-rate comparison.
- Champion-pool tables.
- Role distribution chart.
- Recent matches table.
- Separate shared same-team match section.
- Clear indicators for low sample sizes and unavailable roles.

The interface should show measurements and deltas without implying that a lower
value is always worse. Examples include deaths, game duration, and champion-pool
concentration.

## 12. Security and Privacy

- Read the Riot API key from a Django environment variable.
- Keep `.env` in `.gitignore`.
- Provide `.env.example` with empty or example values only.
- Never include the Riot API key in client-side code or API responses.
- Do not log authorization headers or API keys.
- Validate and normalize user-supplied Riot IDs.
- Configure CORS for known frontend origins only.
- Use CSRF protection for cookie-authenticated requests.
- Avoid exposing Django debug pages or internal exception details in
  production.
- Use mocked Riot responses in tests.
- Do not commit the SQLite database or downloaded raw account data.

## 13. Testing Strategy

### Backend

- Unit-test champion-pool calculations.
- Unit-test role grouping and low-sample handling.
- Integration-test Riot ID resolution with recorded fixtures.
- Integration-test match caching and deduplication.
- Test `403`, `404`, `429`, timeout, and malformed-response handling.
- Test queue filtering and sample-size limits.
- Test Team Impact score bounds and role-aware ranking.
- Test Support/Jungle scoring fairness and deterministic rank labels.
- Test Team Impact request validation and Riot error propagation.

### Frontend

- Test the search form and validation.
- Test comparison cards with complete, partial, and empty data.
- Test role labels such as `ADC` and `Support`.
- Test low-sample warnings.
- Test accessible tables and charts.

### End-to-end

- Use Playwright with a deterministic mocked backend.
- Cover a successful two-player comparison.
- Cover an unknown Riot ID.
- Cover players with no shared role.
- Cover the Riot API rate-limit error state.
- Cover a shared same-team match and its impact rating.

No automated test should require a real Riot API key.

## 14. Delivery Plan

### Phase 1: Foundation

- Initialize Git.
- Scaffold Django and React.
- Add package manifests and dependency lockfiles.
- Add environment templates.
- Configure formatting, linting, and tests.
- Replace placeholder commands and paths in `AGENTS.md`.

### Phase 2: Riot Integration

- Implement Riot ID resolution.
- Implement regional routing.
- Fetch recent match IDs for the selected ranked queue.
- Fetch and cache match details.
- Add fixture-based tests.

### Phase 3: Analytics

- Calculate player summaries.
- Calculate champion pools and win rates.
- Group matches by role.
- Determine shared-role compatibility.
- Detect shared same-team matches and calculate their impact ratings.

### Phase 4: Frontend

- Build the two-player search flow.
- Build summary and comparison components.
- Add champion-pool and role-distribution visualizations.
- Add empty, partial, and error states.
- Make the interface responsive.

### Phase 5: Review and Hardening

- Run backend, frontend, and Playwright tests.
- Run linting and production builds.
- Apply the security-best-practices review.
- Have `code_reviewer` review the complete diff.
- Resolve all material findings before approval.

### Phase 6: Optional Expansion

- Match Timeline processing.
- Gold, XP, and CS differences at 10 and 15 minutes.
- Lane-opponent identification within individual matches.
- Additional queues.
- Cross-region comparisons.
- Saved comparisons.
- User accounts and comparison history.
- PostgreSQL deployment.

## 15. Recommended MVP Defaults

| Setting | Default |
| --- | --- |
| Platform | `EUW1` |
| Queue options | Ranked Solo/Duo `420`; Ranked Flex `440` |
| Matches per player | 20 |
| Minimum shared-role sample | 3 |
| Shared same-team matches displayed | Up to 10 |
| Role source | `teamPosition` |
| Player overall rating | Not included |

## 16. Success Criteria

The MVP is successful when:

1. A user can enter two valid Riot IDs and start a comparison.
2. Both accounts are resolved through the Riot API.
3. Their recent matches for the selected ranked queue are fetched and cached.
4. Champion pool, win rate, KDA, and role-specific metrics are accurate.
5. The application only compares the players within shared roles.
6. Shared same-team matches are clearly distinguished from aggregate comparisons.
7. API errors and rate limits produce useful, non-sensitive messages.
8. Backend, frontend, and browser tests pass.
9. `code_reviewer` approves the completed change.
10. Team Impact ranks exactly five teammates as `MVP`, `2nd`, `3rd`, `4th`,
    and `TROLL XD` using a documented role-aware score.

## 17. Open Decisions Before Implementation

- Should user accounts be included in the MVP, or only anonymous comparisons?
- Should normal and ARAM queues be selectable in a later release?
- Should Champion Mastery always appear, or only when requested?
- What match-history window should define "recent": match count, time window,
  or both?
- Should the application support players from different regions in the MVP?
- What deployment platform will host the frontend and Django backend?

