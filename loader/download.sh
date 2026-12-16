#!/usr/bin/env bash
set -eu
mkdir -p .cache/input
cd .cache/input
fetch() {
    [ -s "$2" ] || (curl -fLsS --retry 3 "$1" -o "$2.part" && mv "$2.part" "$2")
}
ifc=https://media.githubusercontent.com/media/buildingSMART-Community/Community-Sample-Test-Files/9246c02f479e39f928ce11545f89c9b53023a932/IFC%202.3.0.1%20%28IFC%202x3%29
fetch "$ifc/Duplex%20Apartment/Duplex_A_20110907.ifc" Duplex.ifc
for name in Clinic_Architectural Clinic_HVAC; do
    fetch "$ifc/Medical-Dental%20Clinic/$name.ifc" "$name.ifc"
done
sha256sum -c ../../mapping/ifc.sha256
fetch https://zenodo.org/records/5951008/files/Building_59.zip?download=1 Building_59.zip
echo "0026b63b5602d3b44743c466e08a19b5  Building_59.zip" | md5sum -c -
fetch https://zenodo.org/records/3887306/files/buds-lab/building-data-genome-project-2-v1.0.zip?download=1 bdg.zip
echo "44393dc4cf61e84dec105e955368c890  bdg.zip" | md5sum -c -
