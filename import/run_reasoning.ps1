param(
  [Parameter(Mandatory=$true)]
  [ValidateSet("resume","jobposting")]
  [string]$Type,

  [Parameter(Mandatory=$true)]
  [int[]]$Id,

  # 입력 TTL 경로(선택)
  [string]$ResumeTtl = "",
  [string]$JobpostingTtl = ""
)

$ErrorActionPreference = "Stop"

# --- paths ---
$Robot  = ".\robot.jar"
$Schema = ".\import\sample.owl"
$Seed   = ".\import\seed.ttl"

$Merged   = ".\import\merged.owl"
$Reasoned = ".\import\reasoned.owl"

foreach ($oneId in $Id) {

  # id padding (3자리)
  $idStr = $oneId.ToString("D3")

  Write-Host "==============================="
  Write-Host "PROCESSING $Type id=$idStr"
  Write-Host "==============================="

  # 입력 TTL 자동 선택
  $resumeTtlPath     = $ResumeTtl
  $jobpostingTtlPath = $JobpostingTtl

  if ([string]::IsNullOrWhiteSpace($resumeTtlPath) -and $Type -eq "resume") {
    $resumeTtlPath = ".\import\resumes\resume_$idStr.ttl"
  }

  if ([string]::IsNullOrWhiteSpace($jobpostingTtlPath) -and $Type -eq "jobposting") {
    $jobpostingTtlPath = ".\import\jobpostings\jobposting_$idStr.ttl"
  }

  # --- build merge args ---
  $mergeArgs = @(
    "merge",
    "--input", $Schema,
    "--input", $Seed
  )

  if (-not [string]::IsNullOrWhiteSpace($resumeTtlPath)) {
    $mergeArgs += @("--input", $resumeTtlPath)
  }

  if (-not [string]::IsNullOrWhiteSpace($jobpostingTtlPath)) {
    $mergeArgs += @("--input", $jobpostingTtlPath)
  }

  $mergeArgs += @("--output", $Merged)

  Write-Host "==> MERGE"
  & java -jar $Robot @mergeArgs

  Write-Host "==> REASON (HermiT)"
  & java -jar $Robot reason `
    --reasoner hermit `
    --input $Merged `
    --axiom-generators "ClassAssertion PropertyAssertion" `
    --output $Reasoned

  Write-Host "==> DELTA (reasoned - merged) -> TTL"
  & python .\import\make_inferred_delta.py --type $Type --id $idStr
}

Write-Host "ALL DONE. type=$Type ids=$($Id -join ',')"
