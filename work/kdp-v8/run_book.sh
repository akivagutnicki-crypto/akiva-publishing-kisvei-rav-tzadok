#!/bin/bash
# usage: run_book.sh <key> <src.docx>
set -e; cd /tmp/claude-0/v8; k=$1; s=$2
python3 apply_set.py $s specs/$k.py k/${k}_a.docx
python3 notes_kdp.py k/${k}_a.docx k/${k}_b.docx k/${k}.rep.json
python3 ashk.py k/${k}_b.docx k/${k}_c0.docx
python3 post_edit.py k/${k}_c0.docx specs/$k.py k/${k}_c.docx
python3 scan.py k/${k}_c.docx
python3 tokdp.py specs/${k}_book.py k/${k}_c.docx k/${k}_kdp.docx
