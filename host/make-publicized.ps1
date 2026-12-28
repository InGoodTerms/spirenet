# Regenerates host\publicized\sts2.dll (compile-time reference only) from the pinned host\game\sts2.dll.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
dotnet run --project "$here\tools\Publicizer\Publicizer.csproj" -c Release -- `
  "$here\game\sts2.dll" "$here\publicized\sts2.dll" `
  --expect-sha256 2472b7255d586efbb6c5cf5bc04aa56c8a90cb9bdf783b8bff0485d92beda2ec
if ($LASTEXITCODE -ne 0) { throw "Publicizer failed with exit code $LASTEXITCODE" }
