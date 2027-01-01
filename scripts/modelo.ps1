# Sirve el modelo local. Solo escucha en 127.0.0.1: nadie más en la red puede usarlo. Ctrl+C para detenerlo.
# La primera vez descarga el modelo; después lo carga de la carpeta, sin red.
param([string]$Ovms = "C:\IA\ovms\ovms.exe", [string]$Modelos = "C:\IA\modelos", [string]$Modelo = "OpenVINO/Qwen3-1.7B-int4-ov")
if (-not (Test-Path $Ovms)) { Write-Error "No encuentro $Ovms. Sigue el paso 2 del README."; exit 1 }
$carpeta = Join-Path $Modelos ($Modelo -replace "/", "\")
if (Test-Path (Join-Path $carpeta "openvino_model.xml")) { $origen = @("--model_path", $carpeta, "--model_name", $Modelo) }
else { $origen = @("--source_model", $Modelo, "--model_repository_path", $Modelos) }
# 1 GB de memoria de conversación en formato compacto y hasta 4 solicitudes a la vez: el agente manda una.
& $Ovms --rest_port 8000 --rest_bind_address 127.0.0.1 @origen --task text_generation --target_device CPU --cache_size 1 --kv_cache_precision u8 --max_num_seqs 4 --tool_parser hermes3 --reasoning_parser qwen3
