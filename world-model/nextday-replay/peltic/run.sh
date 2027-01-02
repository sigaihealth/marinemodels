#!/bin/bash
set -eu
umask 077
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c protocol.sha256
test ! -f answers.csv
test ! -e ranks-receipt.sha256
python -Bu ocean.py
python -Bu predict.py
sha256sum protocol.sha256 fields.csv ridge.npz ranks/* > ranks-receipt.sha256
sha256sum -c ranks-receipt.sha256
python -m zipfile -c ~/peltic-ranks-0101.zip ranks ranks-receipt.sha256 fields.csv ridge.npz protocol.sha256
sha256sum ~/peltic-ranks-0101.zip
