param([Parameter(Mandatory=$true)][string]$Plan)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$config=Get-Content -LiteralPath $Plan -Raw -Encoding UTF8 | ConvertFrom-Json
$stage=[IO.Path]::GetFullPath((Split-Path -Parent $Plan));$root=[IO.Path]::GetFullPath($config.install_dir)
if($config.ui_schema -ne 1 -or $config.run_token -notmatch '^[0-9a-f]{32}$'){throw 'Invalid update-window protocol.'}
$workerFile=Join-Path $stage 'update_install.ps1'
if(-not (Test-Path -LiteralPath $workerFile -PathType Leaf)){throw 'Installer helper is missing.'}
$script:worker=$null;$script:terminal=$false;$script:successful=$false;$script:shownFailure=$false;$watch=[Diagnostics.Stopwatch]::StartNew()
$labels=@{starting='启动安装器';validation='核对安装计划';verify_payload='校验安装文件';wait_exit='等待原程序退出';backup='备份原程序文件';install='替换程序文件';verify_installed='校验更新后的程序';start_application='启动新版本';confirm_startup='等待主窗口和版本确认';cleanup='清理安装临时文件';complete='更新完成';rollback='恢复原程序';failed='更新未完成'}
function ReadJson($Path){
    try{
        $stream=[IO.File]::Open($Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
        try{$reader=[IO.StreamReader]::new($stream,[Text.Encoding]::UTF8);try{return ($reader.ReadToEnd() | ConvertFrom-Json)}finally{$reader.Dispose()}}finally{$stream.Dispose()}
    }catch{return $null}
}
function Ready {
    $sha=[Security.Cryptography.SHA256]::Create();$inputStream=[IO.File]::OpenRead($Plan)
    try{$hash=[BitConverter]::ToString($sha.ComputeHash($inputStream)).Replace('-','').ToLowerInvariant()}finally{$inputStream.Dispose();$sha.Dispose()}
    $value=@{token=$config.run_token;pid=$PID;window=$form.Handle.ToInt64();plan_sha256=$hash} | ConvertTo-Json -Compress
    $file=Join-Path $stage 'window-ready.json';$temp=$file+'.tmp';[IO.File]::WriteAllText($temp,$value,(New-Object Text.UTF8Encoding($false)))
    if([IO.File]::Exists($file)){[IO.File]::Replace($temp,$file,$null)}else{[IO.File]::Move($temp,$file)}
}
function New-UiControl($type,$x,$y,$w,$h,$text,$size,$color,$bg,$style='Regular'){
    $c=New-Object "Windows.Forms.$type"
    $c.Font=[Drawing.Font]::new('Microsoft YaHei UI',$size,[Drawing.FontStyle]$style,[Drawing.GraphicsUnit]::Pixel)
    $c.ForeColor=[Drawing.ColorTranslator]::FromHtml($color)
    $c.BackColor=[Drawing.ColorTranslator]::FromHtml($bg)
    if($type -eq 'Label'){$c.TextAlign='MiddleLeft'}
    if($type -eq 'Button'){
        $c.FlatStyle='Flat';$c.FlatAppearance.BorderSize=0
        $c.FlatAppearance.MouseOverBackColor=[Drawing.ColorTranslator]::FromHtml('#465569')
        $c.Cursor='Hand'
    }
    $c.Text=$text;$c.SetBounds($x,$y,$w,$h)
    $form.Controls.Add($c)
    return $c
}
$base='#171d25';$surface='#252d38';$muted='#a8b8c9';$accent='#66c0f4'
$form=New-Object Windows.Forms.Form
$product=if('WebVideoDownloader' -like '*Lite'){'Web Video Downloader Lite'}else{'Web Video Downloader'}
$form.Text='正在安装更新 · '+$product
$form.FormBorderStyle='None';$form.StartPosition='CenterScreen';$form.AutoScaleMode='None'
$form.ClientSize=[Drawing.Size]::new(660,316)
$form.BackColor=[Drawing.ColorTranslator]::FromHtml($base)
$form.Add_Paint({param($sender,$e)  $brush=[Drawing.SolidBrush]::new($title.BackColor);try{$e.Graphics.FillRectangle($brush,1,43,658,($sender.Height-117))}finally{$brush.Dispose()};$e.Graphics.DrawRectangle([Drawing.Pens]::DarkSlateGray,0,0,$sender.Width-1,$sender.Height-1)})
$header=New-UiControl Label 1 1 577 42 ('     '+$product+'    /    软件更新') 13 $muted $base
$header.Add_MouseDown({param($sender,$e) if($e.Button -eq 'Left'){$script:drag=$e.Location;$sender.Capture=$true}})
$header.Add_MouseMove({param($sender,$e) if($script:drag -and $e.Button -eq 'Left'){$form.Left+=$e.X-$script:drag.X;$form.Top+=$e.Y-$script:drag.Y}})
$header.Add_MouseUp({$script:drag=$null})
$mini=New-UiControl Button 578 1 40 40 '−' 18 $muted $base
$mini.AccessibleName='最小化';$mini.Add_Click({$form.WindowState='Minimized'})
$exitButton=New-UiControl Button 618 1 40 40 '×' 18 $muted $base
$exitButton.FlatAppearance.MouseOverBackColor=[Drawing.Color]::Firebrick
$exitButton.AccessibleName='关闭';$exitButton.Add_Click({$form.Close()})
$title=New-UiControl Label 24 55 612 36 ('更新至 v'+$config.version) 23 '#f3f7fc' $surface Bold
$phase=New-UiControl Label 24 101 345 26 '正在启动安装器' 16 $accent $surface
$metrics=New-UiControl Label 369 101 267 26 '准备中' 14 $accent $surface
$metrics.TextAlign='MiddleRight'
$bar=New-UiControl Panel 24 137 612 7 '' 12 $accent '#10161d'
$fill=New-UiControl Panel 0 0 122 7 '' 12 $accent '#1a9fff'
$bar.Controls.Add($fill)
$elapsed=New-UiControl Label 24 153 612 24 '' 13 $muted $surface
$detail=New-UiControl TextBox 24 184 612 48 '' 13 '#dde6f0' $surface
$detail.Multiline=$true;$detail.ReadOnly=$true;$detail.BorderStyle='None';$detail.Height=48;$detail.ScrollBars='Vertical'
$detail.TabStop=$false;$detail.Visible=$false
$note=New-UiControl Label 24 185 612 44 '后台安装会隐藏此窗口。成功后自动启动新版本，失败时重新显示此窗口。' 13 $muted $surface
$logs=New-UiControl Button 24 260 134 34 '查看安装日志' 14 '#dce7f1' '#364352'
$repair=New-UiControl Button 342 260 142 34 '修复与回退' 14 '#dce7f1' '#364352'
$close=New-UiControl Button 494 260 142 34 '关闭' 14 '#ffffff' '#1876b1'
$repair.Visible=$false;$close.Visible=$false
$backgroundButton=New-UiControl Button 494 260 142 34 '后台安装' 14 '#ffffff' '#1876b1'
$backgroundButton.Add_Click({if(-not $script:terminal){$form.Hide()}})


function Show-InstallDetail($message){
    $detail.Visible=!!$message
    $note.Visible=!$message
    if($detail.Text -ne $message){
        $bounds=[Drawing.Size]::new(($detail.Width-8),32767)
        $height=[Windows.Forms.TextRenderer]::MeasureText($message,$detail.Font,$bounds,('WordBreak, NoPrefix')).Height
        $detail.ScrollBars=if($height -gt $detail.Height-4){'Vertical'}else{'None'}
        $detail.Text=$message
    }
}
$logs.Add_Click({$path=Join-Path $stage 'install.log';if(Test-Path -LiteralPath $path){Start-Process -FilePath 'notepad.exe' -ArgumentList ('"'+$path+'"') -WindowStyle Normal}})
$repair.Add_Click({$path=Join-Path $root '修复与回退.cmd';if(Test-Path -LiteralPath $path){Start-Process -FilePath $path -WorkingDirectory $root -WindowStyle Normal}})

$close.Add_Click({$form.Close()})
$form.Add_FormClosing({param($sender,$eventArgs) if(-not $script:terminal){$eventArgs.Cancel=$true;$note.Text='安装中无法关闭。可最小化到任务栏，或选择后台安装隐藏窗口。'}})
function Failure($Text){
    $script:terminal=$true;$script:shownFailure=$true
    $phase.Text='更新未完成';$phase.ForeColor=[Drawing.Color]::Salmon
    $metrics.Text='';$fill.Left=0;$fill.Width=$bar.Width;$fill.BackColor=$phase.ForeColor
    $form.Height=404;$form.Invalidate()
    $detail.Height=100;$detail.ScrollBars='Vertical'
    Show-InstallDetail $Text
    $note.Top=285;$note.Visible=$true;$note.Text='安装资料已保留，可查看日志或使用独立修复入口。'
    $backgroundButton.Visible=$false;$close.Visible=$true
    $repair.Visible=(Test-Path -LiteralPath (Join-Path $root '修复与回退.cmd'))
    $logs.Top=$repair.Top=$close.Top=348
    $form.WindowState='Normal'
    if(-not $form.Visible){$form.Show()}
    $form.Activate()
}
$form.Add_Shown({
    try{
        $script:worker=Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',('"'+$workerFile+'"'),'-Plan',('"'+$Plan+'"')) -WorkingDirectory $stage -WindowStyle Hidden -PassThru
        Ready
    }catch{Failure ('安装进程启动失败，原程序文件未被替换。'+[Environment]::NewLine+$_.Exception.Message)}
})
$timer=New-Object Windows.Forms.Timer;$timer.Interval=150
$timer.Add_Tick({
    if($script:shownFailure){return}
    $progress=ReadJson (Join-Path $stage 'progress.json')
    $elapsed.Text=('本次交接已用 '+[int]$watch.Elapsed.TotalSeconds+' 秒')
    if($progress -and $progress.token -eq $config.run_token){
        $phase.Text=$(if($labels.ContainsKey($progress.phase)){$labels[$progress.phase]}else{$progress.phase})
        if($progress.total -gt 0){
            $percent=[Math]::Max(0,[Math]::Min(100,[int](100*$progress.done/$progress.total)))
            $fill.Left=0;$fill.Width=[int]($bar.Width*$percent/100)
            $metrics.Text=('{0} / {1} 项    {2}%' -f $progress.done,$progress.total,$percent)
        }else{
            $fill.Width=122
            $fill.Left=[int](245*(1-[Math]::Cos($watch.Elapsed.TotalSeconds*3)))
            $metrics.Text='处理中…'
        }
        Show-InstallDetail ([string]$progress.detail)
        $delta=[Math]::Max(0,[DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()/1000.0-$progress.updated_at)
        $elapsed.Text=('安装已用 '+[int]($progress.elapsed+$delta)+' 秒 · 本阶段 '+[int]($progress.phase_elapsed+$delta)+' 秒')
    }
    if($script:worker){
        $script:worker.Refresh()
        if($script:worker.HasExited){
            $result=ReadJson (Join-Path $stage 'result.json')
            if($result -and $result.token -eq $config.run_token -and $result.installer_pid -eq $script:worker.Id){
                if($result.ok){$script:terminal=$true;$script:successful=$true;$form.Close()}
                else{
                    $rollback=switch($result.rollback_state){'restored'{'原程序已恢复并校验。'} 'failed'{'原程序未能完整恢复，需要独立修复。'} default{'未进入程序替换，无需回滚。'}}
                    $failed=$(if($labels.ContainsKey($result.failed_phase)){$labels[$result.failed_phase]}else{$result.failed_phase})
                    Failure ('失败步骤：'+$failed+[Environment]::NewLine+$result.error+[Environment]::NewLine+$rollback+[Environment]::NewLine+$result.restore_error)
                }
            }else{Failure '安装进程已退出，但没有有效的结果记录。程序状态尚未确认，请查看日志或使用独立修复入口。'}
        }
    }
})
$timer.Start()
try{[Windows.Forms.Application]::Run($form)}finally{$timer.Stop();$timer.Dispose();$form.Dispose();if($script:worker){$script:worker.Dispose()}}
if(-not $script:successful){exit 1}
