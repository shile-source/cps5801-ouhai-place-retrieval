param([switch]$PublicData)
$ErrorActionPreference='Stop'
$backendPort=8770;$frontPort=8780;$corpus='data/clean/activity_review_v0_6_20261126/poi_candidates.json'
$binding='configs/activity_v0_6_facts_binding.json'
if($PublicData){$backendPort=8779;$frontPort=8781;$corpus='data/clean/open_activity_v1_20261127/poi_candidates.json';$binding='configs/open_activity_study_binding_20261128.json'}
& (Join-Path $PSScriptRoot '.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'src/demo/port_probe.py') $frontPort
if($LASTEXITCODE -eq 0){Write-Host "Already listening: http://127.0.0.1:$frontPort/";exit 0}
if($LASTEXITCODE -ne 1){throw 'Cannot safely check the product port.'}
& (Join-Path $PSScriptRoot '.venv/Scripts/python.exe') (Join-Path $PSScriptRoot 'src/demo/port_probe.py') $backendPort
if($LASTEXITCODE -ne 0){
    if($PublicData){throw 'Start-Open-Activity-Demo.ps1 must be running first. No model was started.'}
    throw 'Start-Demo.ps1 must be running first. No failed service/model was restarted.'
}
& (Join-Path $PSScriptRoot 'Start-Project.ps1') -PythonArgs @('-u','-m','src.demo.smart_server','--port',"$frontPort",'--backend-port',"$backendPort",'--corpus',$corpus,'--facts-binding',$binding)
exit $LASTEXITCODE
