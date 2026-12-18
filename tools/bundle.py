"""Build the MCP bundle deterministically. Include only code used by the MCP server."""

from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / "manifest.json").read_text())
version = manifest["version"]
repo = "https://github.com/SpaceSheepBoy/media-checks"
files = ["manifest.json", "server.py", "pyproject.toml", "uv.lock"]
for skill in [
    "check-print-size",
    "check-scan-order",
    "plan-audio-size",
    "check-audio-sync",
    "check-hdr-export",
]:
    scripts = list((root / "skills" / skill / "scripts").glob("*.py"))
    assert len(scripts) == 1
    files.append(scripts[0].relative_to(root).as_posix())
out = root / "dist"
out.mkdir(exist_ok=True)
bundle = out / "media-checks.mcpb"
with ZipFile(bundle, "w") as z:
    for name in sorted(files):
        item = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        z.writestr(item, (root / name).read_bytes())
h = sha256(bundle.read_bytes()).hexdigest()
(out / "SHA256SUMS").write_text(f"{h}  {bundle.name}\n")
server = {
    "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
    "name": "io.github.SpaceSheepBoy/media-checks",
    "title": "Media Checks",
    "description": manifest["description"],
    "repository": {"url": repo, "source": "github"},
    "websiteUrl": manifest["homepage"],
    "version": version,
    "packages": [
        {
            "registryType": "mcpb",
            "identifier": f"{repo}/releases/download/v{version}/{bundle.name}",
            "fileSha256": h,
            "transport": {"type": "stdio"},
        }
    ],
}
(root / "server.json").write_text(json.dumps(server, indent=2) + "\n")
print(bundle.name, h)
