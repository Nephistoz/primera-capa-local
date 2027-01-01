# Crea el zip de entrega desde el último commit (sin modelos, .env ni estado) y su SHA-256.
New-Item -ItemType Directory -Force dist | Out-Null
git archive --format=zip --prefix=primera-capa-local/ -o dist/primera-capa-local.zip HEAD
$h = (Get-FileHash dist/primera-capa-local.zip -Algorithm SHA256).Hash.ToLower()
"$h  primera-capa-local.zip" | Out-File dist/SHA256.txt -Encoding ascii
Get-Content dist/SHA256.txt
