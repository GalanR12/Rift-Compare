param(
    [string] $BaseUrl = "http://127.0.0.1:8080"
)

$ErrorActionPreference = "Stop"

function Assert-HttpOk {
    param(
        [string] $Uri,
        [string] $Label
    )

    $response = Invoke-WebRequest -Uri $Uri -UseBasicParsing -TimeoutSec 15
    if ($response.StatusCode -ne 200) {
        throw "$Label returned HTTP $($response.StatusCode)."
    }
    Write-Output "$Label`: HTTP 200"
}

Assert-HttpOk -Uri "$BaseUrl/" -Label "Frontend"
Assert-HttpOk -Uri "$BaseUrl/api/health/" -Label "Backend health"

$health = Invoke-RestMethod -Uri "$BaseUrl/api/health/" -TimeoutSec 15
if ($health.status -ne "ok") {
    throw "Backend health payload did not report status=ok."
}

$requiredPlayerVariables = @(
    "SMOKE_PLAYER_1_GAME_NAME",
    "SMOKE_PLAYER_1_TAG_LINE",
    "SMOKE_PLAYER_1_PLATFORM",
    "SMOKE_PLAYER_2_GAME_NAME",
    "SMOKE_PLAYER_2_TAG_LINE",
    "SMOKE_PLAYER_2_PLATFORM"
)
$missingVariables = $requiredPlayerVariables | Where-Object {
    [string]::IsNullOrWhiteSpace(
        [Environment]::GetEnvironmentVariable($_, "Process")
    )
}
if ($missingVariables.Count -gt 0) {
    Write-Output "HTTP smoke checks passed. Comparison smoke skipped."
}
else {
    $queueId = if ($env:SMOKE_QUEUE_ID) {
        [int] $env:SMOKE_QUEUE_ID
    }
    else {
        420
    }
    $matchCount = if ($env:SMOKE_MATCH_COUNT) {
        [int] $env:SMOKE_MATCH_COUNT
    }
    else {
        10
    }

    $body = @{
        players = @(
            @{
                gameName = $env:SMOKE_PLAYER_1_GAME_NAME
                tagLine = $env:SMOKE_PLAYER_1_TAG_LINE
                platform = $env:SMOKE_PLAYER_1_PLATFORM
            },
            @{
                gameName = $env:SMOKE_PLAYER_2_GAME_NAME
                tagLine = $env:SMOKE_PLAYER_2_TAG_LINE
                platform = $env:SMOKE_PLAYER_2_PLATFORM
            }
        )
        queueId = $queueId
        matchCount = $matchCount
    } | ConvertTo-Json -Depth 5 -Compress

    $comparison = Invoke-RestMethod `
        -Uri "$BaseUrl/api/comparisons/" `
        -Method Post `
        -ContentType "application/json" `
        -Body $body `
        -TimeoutSec 60

    if ($comparison.players.Count -ne 2) {
        throw "Comparison smoke test did not return two player profiles."
    }
    if ($null -eq $comparison.sharedMatches) {
        throw "Comparison response does not contain sharedMatches."
    }

    Write-Output (
        "Comparison smoke passed for {0}; sharedMatches={1}." -f
        $comparison.request.queueName,
        $comparison.sharedMatches.Count
    )
}

$requiredImpactVariables = @(
    "SMOKE_IMPACT_GAME_NAME",
    "SMOKE_IMPACT_TAG_LINE",
    "SMOKE_IMPACT_PLATFORM"
)
$missingImpactVariables = $requiredImpactVariables | Where-Object {
    [string]::IsNullOrWhiteSpace(
        [Environment]::GetEnvironmentVariable($_, "Process")
    )
}
if ($missingImpactVariables.Count -gt 0) {
    Write-Output "Team Impact smoke skipped."
}
else {
    $impactQueueId = if ($env:SMOKE_QUEUE_ID) {
        [int] $env:SMOKE_QUEUE_ID
    }
    else {
        420
    }
    $impactMatchCount = if ($env:SMOKE_MATCH_COUNT) {
        [int] $env:SMOKE_MATCH_COUNT
    }
    else {
        10
    }
    $impactBody = @{
        player = @{
            gameName = $env:SMOKE_IMPACT_GAME_NAME
            tagLine = $env:SMOKE_IMPACT_TAG_LINE
            platform = $env:SMOKE_IMPACT_PLATFORM
        }
        queueId = $impactQueueId
        matchCount = $impactMatchCount
    } | ConvertTo-Json -Depth 5 -Compress

    $impact = Invoke-RestMethod `
        -Uri "$BaseUrl/api/team-impact/" `
        -Method Post `
        -ContentType "application/json" `
        -Body $impactBody `
        -TimeoutSec 60

    if ($impact.player.puuid -eq "") {
        throw "Team Impact smoke test did not resolve the player."
    }
    if ($null -eq $impact.games -or $null -eq $impact.teammateSummary) {
        throw "Team Impact response is missing games or teammateSummary."
    }
    if ($impact.games.Count -gt 0 -and $impact.games[0].players.Count -ne 5) {
        throw "Team Impact game did not return five team players."
    }

    $rankLabels = @("MVP", "2nd", "3rd", "4th", "TROLL XD")
    foreach ($game in $impact.games) {
        foreach ($player in $game.players) {
            if ($player.rankLabel -notin $rankLabels) {
                throw "Unexpected Team Impact rank label: $($player.rankLabel)."
            }
        }
    }

    Write-Output (
        "Team Impact smoke passed for {0}; games={1}; teammates={2}." -f
        $impact.request.queueName,
        $impact.games.Count,
        $impact.teammateSummary.Count
    )
}
