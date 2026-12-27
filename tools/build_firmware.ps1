param([ValidateSet('camera','bridge','all')] [string]$Target = 'camera',
      [string]$BuildRoot = (Join-Path (Split-Path -Parent $PSScriptRoot) 'build'))
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$cli = $env:ARDUINO_CLI
if (!$cli) { $cli = (Get-Command arduino-cli.exe -ErrorAction SilentlyContinue).Source }
if (!$cli) { $cli = Join-Path $env:LOCALAPPDATA 'Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe' }
if (!(Test-Path -LiteralPath $cli)) { throw 'Set ARDUINO_CLI to the arduino-cli executable.' }
function Build-CameraSketch([string]$SketchName,[string]$Board,[string]$Subdir) {
    $build = Join-Path $BuildRoot $Subdir
    $sketch = Join-Path $Root "firmware\$SketchName"
    New-Item -ItemType Directory -Path $build -Force | Out-Null
    & $cli compile --fqbn $Board --build-path $build $sketch
    if ($LASTEXITCODE -ne 0) { throw "Failed to compile $SketchName" }
}
if ($Target -ne 'bridge') {
    Build-CameraSketch 'Raw8Probe' 'esp32:esp32:esp32cam:FlashFreq=40,FlashMode=dio,PartitionScheme=huge_app' 'raw8'
}
if ($Target -ne 'camera') {
    Build-CameraSketch 'XIAO_UART_Bridge' 'esp32:esp32:XIAO_ESP32S3:USBMode=hwcdc,CDCOnBoot=default' 'bridge'
}
