"""Genera sbom.json: dependencias de Python (uv.lock) más el modelo y OVMS, que se instalan aparte."""
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).parents[1]
APACHE = [{"license": {"id": "Apache-2.0"}}]
EXTERNOS = [
    {"type": "machine-learning-model", "bom-ref": "modelo-qwen3-1.7b-int4", "name": "OpenVINO/Qwen3-1.7B-int4-ov", "version": "6f32d81e9deebeca30bb5490a7176cf4fa8c79e3", "licenses": APACHE,
     "hashes": [{"alg": "SHA-256", "content": "2f15d719cab2e475444ff84d77d432ecf757e0ec5b93dc1b48710802f96ef34f"}], "description": "El SHA-256 es de openvino_model.bin.",
     "externalReferences": [{"type": "distribution", "url": "https://huggingface.co/OpenVINO/Qwen3-1.7B-int4-ov"}]},
    {"type": "application", "bom-ref": "servidor-ovms", "name": "OpenVINO Model Server (Windows)", "version": "2026.5.1", "licenses": APACHE,
     "hashes": [{"alg": "SHA-256", "content": "c78aea96296e15919b18c57c53cfdfde2e521844a56471df140930f46e7a680a"}], "description": "SHA-256 medido de ovms_windows.zip; no se comparó con uno publicado.",
     "externalReferences": [{"type": "distribution", "url": "https://github.com/openvinotoolkit/model_server/releases/tag/v2026.5.1"}]},
]
r = subprocess.run(["uv", "export", "--format", "cyclonedx1.5", "--no-dev", "--frozen", "--preview-features", "sbom-export"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
if r.returncode:
    sys.exit(r.stderr)
d = json.loads(r.stdout)
d["components"] += EXTERNOS
(RAIZ / "sbom.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"sbom.json: {len(d['components'])} componentes")
