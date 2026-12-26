# 클립보드에 파일을 얹었다가 있던 것을 돌려놓는다 — teams_draft.ps1 이 점으로 싣는다(. teams_clip.ps1). STA 셸에서만 돈다.
#   $kept = Copy-Clipboard; Write-ClipFile $paths; …; Restore-Clipboard $kept

Add-Type -AssemblyName System.Windows.Forms
$ClipTries, $ClipWaitMs = 20, 100      # 다른 앱이 클립보드를 쥔 동안 기다린다

function Copy-Clipboard {
  $now = [Windows.Forms.Clipboard]::GetDataObject()
  $kept = New-Object Windows.Forms.DataObject
  foreach ($format in $now.GetFormats($false)) {
    # 앱이 저만 아는 꼴로 둔 것은 못 꺼낸다 — 나머지 꼴로 붙여 넣기가 된다
    try { $data = $now.GetData($format, $false) } catch { continue }
    if ($null -ne $data) { $kept.SetData($format, $false, $data) }
  }
  return $kept
}

function Write-ClipFile([string[]]$Paths) {
  $list = New-Object Collections.Specialized.StringCollection
  $list.AddRange($Paths)
  $files = New-Object Windows.Forms.DataObject
  $files.SetFileDropList($list)
  [Windows.Forms.Clipboard]::SetDataObject($files, $true, $ClipTries, $ClipWaitMs)
}

function Restore-Clipboard($Kept) {
  if ($Kept.GetFormats($false).Count) { [Windows.Forms.Clipboard]::SetDataObject($Kept, $true, $ClipTries, $ClipWaitMs) }
  else { [Windows.Forms.Clipboard]::Clear() }
}
