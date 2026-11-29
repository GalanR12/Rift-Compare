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
    exit 0
}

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
