#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
dest="${1:-$root/build/flutter}"
mkdir -p "$(dirname "$dest")"
if [ -e "$dest" ]; then echo "Destination must not exist" >&2; exit 1; fi
flutter create --project-name nexus360 --org io.nexus360 --platforms=android,ios,windows,linux,macos "$dest"
cp "$root/apps/client/pubspec.yaml" "$dest/pubspec.yaml"
mkdir -p "$dest/assets"
cp "$root/release/direct-store.json" "$dest/assets/direct-store.json"
cp "$root/release/omni360-discovery.json" "$dest/assets/omni360-discovery.json"
printf "analyzer:\n  errors:\n    unused_import: error\n" > "$dest/analysis_options.yaml"
cp "$root/apps/client/lib/"*.dart "$dest/lib/"
cp "$root/apps/client/test/"*.dart "$dest/test/"
mkdir -p "$dest/tool"
cp "$root/apps/client/tool/"*.dart "$dest/tool/"
mkdir -p "$dest/android/app/src/main/res/drawable"
cp "$root/apps/client/android/nexus_launcher.xml" "$dest/android/app/src/main/res/drawable/nexus_launcher.xml"
python3 - "$dest/android/app/src/main/AndroidManifest.xml" "$dest/ios/Runner/Info.plist" <<'PY'
import sys, xml.etree.ElementTree as ET, plistlib
manifest,ios=sys.argv[1:]
ns='http://schemas.android.com/apk/res/android'
ET.register_namespace('android',ns)
tree=ET.parse(manifest); root=tree.getroot()
root.insert(0,ET.Element('uses-permission',{f'{{{ns}}}name':'android.permission.INTERNET'}))
app=root.find('application')
app.set(f'{{{ns}}}label','Nexus360')
app.set(f'{{{ns}}}icon','@drawable/nexus_launcher')
app.set(f'{{{ns}}}roundIcon','@drawable/nexus_launcher')
tree.write(manifest,encoding='unicode')
with open(ios,'rb') as f: info=plistlib.load(f)
info['NSLocalNetworkUsageDescription']='Descobrir e conectar consoles Nexus360 na rede local.'
with open(ios,'wb') as f: plistlib.dump(info,f)
PY
