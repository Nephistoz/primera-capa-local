# Compara el zip con su SHA-256. Detecta un archivo dañado o cambiado, no demuestra quién lo hizo.
$esperado = (Get-Content dist\SHA256.txt).Split(" ")[0]
$medido = (Get-FileHash dist\primera-capa-local.zip -Algorithm SHA256).Hash.ToLower()
if ($medido -eq $esperado) { "OK  $medido" } else { Write-Error "NO COINCIDE: $medido"; exit 1 }
