[CmdletBinding()]
param(
    [string]$BrowserPath,
    [string]$PreviewDirectory
)

$ErrorActionPreference = 'Stop'
$mermaidVersion = '12.2.0'
$diagramRoot = $PSScriptRoot

if (-not $BrowserPath) {
    $browserCandidates = @(
        (Join-Path $env:ProgramFiles 'Google\Chrome\Application\chrome.exe'),
        (Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'),
        (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe')
    )
    $BrowserPath = $browserCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $BrowserPath -or -not (Test-Path -LiteralPath $BrowserPath)) {
    throw 'Supply -BrowserPath with the path to an installed Chrome or Edge executable.'
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw 'Node.js and npm are required only for rendering these documentation diagrams.'
}

$browserConfigPath = Join-Path ([System.IO.Path]::GetTempPath()) ('coadapt-mermaid-' + [guid]::NewGuid().ToString('N') + '.json')
$browserConfig = @{ executablePath = $BrowserPath; headless = $true } | ConvertTo-Json
[System.IO.File]::WriteAllText($browserConfigPath, $browserConfig, [System.Text.UTF8Encoding]::new($false))
$previousSkipDownload = $env:PUPPETEER_SKIP_DOWNLOAD

try {
    $env:PUPPETEER_SKIP_DOWNLOAD = 'true'
    if ($PreviewDirectory) {
        New-Item -ItemType Directory -Path $PreviewDirectory -Force | Out-Null
        $PreviewDirectory = (Resolve-Path -LiteralPath $PreviewDirectory).Path
    }
    $diagramSources = Get-ChildItem -LiteralPath $diagramRoot -Filter '*.mmd' | Sort-Object Name
    foreach ($source in $diagramSources) {
        $svgPath = Join-Path $diagramRoot ($source.BaseName + '.svg')
        Write-Host ('Rendering ' + $source.Name)
        & npm exec --yes --package "@mermaid-js/mermaid-cli@$mermaidVersion" -- mmdc -i $source.FullName -o $svgPath -p $browserConfigPath -b white --no-font-embed
        if ($LASTEXITCODE -ne 0) { throw ('SVG rendering failed: ' + $source.Name) }
        if ($PreviewDirectory) {
            $pngPath = Join-Path $PreviewDirectory ($source.BaseName + '.png')
            & npm exec --yes --package "@mermaid-js/mermaid-cli@$mermaidVersion" -- mmdc -i $source.FullName -o $pngPath -p $browserConfigPath -b white
            if ($LASTEXITCODE -ne 0) { throw ('PNG rendering failed: ' + $source.Name) }
        }
    }
} finally {
    $env:PUPPETEER_SKIP_DOWNLOAD = $previousSkipDownload
    if (Test-Path -LiteralPath $browserConfigPath) {
        Remove-Item -LiteralPath $browserConfigPath -Force
    }
}
