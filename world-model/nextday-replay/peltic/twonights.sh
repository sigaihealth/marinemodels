#!/bin/bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c protocol.sha256
sha256sum -c ranks-receipt.sha256
sha256sum -c grade.sha256
mkdir two-nights
cp -r fields.csv input ocean.py FOLLOWUP.md two-nights/
for file in predict.py score.py; do
  test "$(grep -c 'hours=36)' "$file")" = 1
  sed 's/hours=36)/hours=48)/' "$file" > "two-nights/$file"
done
(
  cd two-nights
  sha256sum FOLLOWUP.md predict.py score.py ocean.py fields.csv input/* >protocol.sha256
  python -Bu predict.py
  sha256sum protocol.sha256 ranks/* > ranks-receipt.sha256
  python -c 'import pandas as pd; a,b=[pd.read_csv(f+"ranks/paired_seeds.csv")for f in ("../","")];assert a[["key","seed","ocean"]].equals(b[["key","seed","ocean"]])'
  cp ../answers.csv .
  python -Bu score.py
  sha256sum answers.csv grade/* >grade.sha256
)
sha256sum -c grade.sha256
python -m zipfile -c ~/peltic-checked-0101.zip grade grade.sha256 score.log two-nights
sha256sum ~/peltic-checked-0101.zip
