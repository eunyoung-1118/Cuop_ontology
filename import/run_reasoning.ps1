param(
  [Parameter(Mandatory=$true)][ValidateSet("resume","jobposting")]
  [string]$Type,

  [Parameter(Mandatory=$true)]
  [int]$Id,

  # 입력 TTL 경로(필요한 것만 넣으면 됨)
  [string]$ResumeTtl = "",
  [string]$JobpostingTtl = ""
)

$ErrorActionPreference = "Stop"

# --- paths ---
$Robot = ".\robot.jar"
$Schema = ".\import\sample.owl"
$Seed = ".\import\seed.ttl"

$Merged = ".\import\merged.owl"
$Reasoned = ".\import\reasoned.owl"

# id padding (3자리)
$idStr = $Id.ToString("D3")

# 입력 TTL이 비어있으면 타입에 따라 기본값 자동 선택(원하면 수정)
if ([string]::IsNullOrWhiteSpace($ResumeTtl) -and $Type -eq "resume") {
  $ResumeTtl = ".\import\resumes\resume_$idStr.ttl"
}
if ([string]::IsNullOrWhiteSpace($JobpostingTtl) -and $Type -eq "jobposting") {
  $JobpostingTtl = ".\import\jobpostings\jobposting_$idStr.ttl"
}

# --- build merge args ---
$mergeArgs = @("merge", "--input", $Schema, "--input", $Seed)

if (-not [string]::IsNullOrWhiteSpace($ResumeTtl)) {
  $mergeArgs += @("--input", $ResumeTtl)
}
if (-not [string]::IsNullOrWhiteSpace($JobpostingTtl)) {
  $mergeArgs += @("--input", $JobpostingTtl)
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

Write-Host "DONE. type=$Type id=$idStr"
