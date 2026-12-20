# Stand-in for Unity.exe. FAKE selects the behaviour.
$i = [array]::IndexOf($args, '-testResults'); if ($i -lt 0) { exit 0 }
$x = $args[$i + 1]
$f = '<test-run><test-case fullname="BugRepro.T" result="Failed"><failure><message>{0}</message></failure></test-case></test-run>'
$m = $env:FAKE
if ($m -eq 'flaky') { $c = [int](Get-Content $env:FAKE_CNT -ErrorAction SilentlyContinue) + 1; Set-Content $env:FAKE_CNT $c; $m = if ($c -eq 2) { 'pass' } else { 'bug' } }
switch ($m) {
  'bug' { $f -f 'NullReferenceException' | Set-Content $x }
  'other' { $f -f 'Timeout' | Set-Content $x }
  'pass' { '<test-run><test-case fullname="BugRepro.T" result="Passed"/><test-case fullname="Old" result="Passed"/></test-run>' | Set-Content $x }
  'oldfail' { '<test-run><test-case fullname="Old" result="Failed"/></test-run>' | Set-Content $x }
  'skip' { '<test-run><test-case fullname="BugRepro.T" result="Skipped"/></test-run>' | Set-Content $x }
  'zero' { '<test-run></test-run>' | Set-Content $x }
  'hang' { Start-Sleep 20 }
}
