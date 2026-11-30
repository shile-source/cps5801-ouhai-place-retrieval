# One-command product startup. Existing healthy services are reused; models stay lazy.
param([ValidateSet('Public','Local')][string]$Data='Public',[switch]$OpenBrowser)
$ErrorActionPreference='Stop'
$projectRoot=$PSScriptRoot
$projectPython=Join-Path $projectRoot '.venv\Scripts\python.exe'
if(!(Test-Path -LiteralPath $projectPython)){throw 'Project .venv missing. Follow README installation first.'}
$corpus='data/clean/open_activity_v1_20261127/poi_candidates.json';$backendPort=8779;$frontPort=8781
$backendLauncher='Start-Open-Activity-Demo.ps1';$frontArgs=@('-PublicData')
if($Data -eq 'Local'){
    $corpus='data/clean/activity_review_v0_6_20261126/poi_candidates.json';$backendPort=8770;$frontPort=8780
    $backendLauncher='Start-Demo.ps1';$frontArgs=@()
}
$corpusPath=Join-Path $projectRoot $corpus
if(!(Test-Path -LiteralPath $corpusPath)){throw "Requested $Data source snapshot is unavailable. No service started."}
$expectedHash=(Get-FileHash -LiteralPath $corpusPath -Algorithm SHA256).Hash.ToLowerInvariant()
function Probe-Port([int]$port){
    & $projectPython (Join-Path $projectRoot 'src/demo/port_probe.py') $port
    return $LASTEXITCODE
}
function Read-Status([int]$port){
    $result=Invoke-RestMethod -Uri "http://127.0.0.1:$port/api/status" -TimeoutSec 3
    if($result.corpus_sha256 -ne $expectedHash){throw "Port $port uses a different source snapshot. Stop instead of mixing services."}
    return $result
}
$mutex=New-Object System.Threading.Mutex($false,"Local\CPS5801_ProductStartup_$frontPort")
$ownsMutex=$false
$job=Join-Path $projectRoot ('outputs/app_startup_'+(Get-Date -Format 'yyyyMMdd_HHmmss_ffff'))
$processes=@()
try {
    $ownsMutex=$mutex.WaitOne(0)
    if(!$ownsMutex){throw 'Another startup is checking this product. Wait for its result instead of launching again.'}
    New-Item -ItemType Directory -Path $job | Out-Null
    foreach($spec in @(@{name='backend';port=$backendPort;file=$backendLauncher;extra=@()},@{name='product';port=$frontPort;file='Start-Smart-Demo.ps1';extra=$frontArgs})){
        $port=[int]$spec.port;$probe=Probe-Port $port
        if($probe -eq 0){
            $state=Read-Status $port
            if($spec.name -eq 'backend' -and $null -ne $state.encoder_error){throw 'Existing backend reports a model failure. No restart or retry performed.'}
            if($spec.name -eq 'backend' -and @($state.dense_states.PSObject.Properties|Where-Object {$_.Value -eq 'stopped'}).Count -gt 0){throw 'Existing backend has a stopped model configuration. No retry performed.'}
            if($spec.name -eq 'product' -and !$state.smart_pipeline_version){throw 'Port is not the expected product service.'}
            $processes+=@{service=$spec.name;port=$port;action='reused_verified_listener'}
            continue
        }
        if($probe -ne 1){throw "Cannot safely determine port $port state. No duplicate service started."}
        if($Data -eq 'Local' -and $spec.name -eq 'backend'){
            & (Join-Path $projectRoot 'Start-Project.ps1') -PythonArgs @('-m','src.demo.runtime_policy')
            if($LASTEXITCODE -ne 0){throw 'No validated healthy model lifecycle receipt. No failed model configuration restarted.'}
        }
        $launcher=Join-Path $projectRoot $spec.file
        if($Data -eq 'Local' -and $spec.name -eq 'backend'){
            # Preserve the hash-bound historical launcher and model runtime. This new
            # entry uses the same validated arguments after the bounded port probe.
            $launcher=Join-Path $projectRoot 'Start-Project.ps1'
            $arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$launcher+'"'),
                '-u','-m','src.demo.server','--port','8770','--corpus',$corpus,'--safe-streaming',
                '--dense-precision','float16','--dense-idle-seconds','60',
                '--stop-checkpoint','outputs/residency_repair_20261127/runtime_stop.json',
                '--facts-binding','configs/activity_v0_6_facts_binding.json','--enable-bge')
        }else{$arguments=@('-NoProfile','-ExecutionPolicy','Bypass','-File',('"'+$launcher+'"'))+$spec.extra}
        $child=Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -ArgumentList $arguments -WorkingDirectory $projectRoot -WindowStyle Hidden -RedirectStandardOutput (Join-Path $job ($spec.name+'.stdout.log')) -RedirectStandardError (Join-Path $job ($spec.name+'.stderr.log')) -PassThru
        $deadline=(Get-Date).AddSeconds(30);$ready=$false
        do {
            Start-Sleep -Milliseconds 250
            if($child.HasExited){throw "The $($spec.name) launcher exited. Inspect logs in $job; no automatic retry."}
            if((Probe-Port $port) -eq 0){$state=Read-Status $port;$ready=$true;break}
        }while((Get-Date) -lt $deadline)
        if(!$ready){throw "The $($spec.name) did not become healthy in time. Inspect $job before another attempt."}
        if($spec.name -eq 'product' -and !$state.smart_pipeline_version){throw 'New service is not the expected product.'}
        $processes+=@{service=$spec.name;port=$port;action='started_and_verified';launcher_pid=$child.Id}
    }
    $url="http://127.0.0.1:$frontPort/"
    $report=@{status='product_ready';data=$Data;url=$url;source_sha256=$expectedHash;services=$processes;model_loaded_by_launcher=$false;observed_dense_states=$state.dense_states;automatic_model_retry=$false}
    $report|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $job 'startup.json') -Encoding UTF8
    Write-Output "Ready: $url"
    Write-Output "Startup record: $job"
    if($OpenBrowser){Start-Process $url}
}catch {
    if(Test-Path -LiteralPath $job){@{status='startup_stopped_no_retry';error=$_.Exception.Message;services=$processes}|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $job 'startup.json') -Encoding UTF8}
    throw
}finally {
    if($ownsMutex){$mutex.ReleaseMutex()}
    $mutex.Dispose()
}
