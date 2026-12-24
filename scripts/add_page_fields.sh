#!/bin/sh
# Usage: scripts/add_page_fields.sh <pdf dir>
# Maps every still-unmapped text widget on the listed pages with positional keys p<page>:w<n> (reading order) and printed-word captions,
# then marks the pages visually checked only after a person has rendered them (see KNOWN_ISSUES V1-PAGEFIELDS).
set -e
D="$1"; R="$(cd "$(dirname "$0")/.." && pwd)"; S="$R/data/pdf_field_maps"; C="$R/data/pdf_captions"
one() { # form page
  python3 -I "$R/scripts/add_region_fields.py" "$D/f$1--2025.pdf" "$2" w 0 2000 "$S/$1-2025.json" "$S/$1-2025.json" "$C/$1-2025.captions.json"
}
for p in 2 3 4; do one 1065 $p; done
for p in 2 4 5; do one 1120 $p; done
one 1120s 2
for p in 3 4 5 6 7 8 9; do one 3800 $p; done
one 8825 2
one 8990 3
one 8995a 2
