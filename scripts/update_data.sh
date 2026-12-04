#!/usr/bin/env bash
# Download or update the collected data (GitHub 'data' branch) into data-branch/
set -e
cd "$(dirname "$0")/.."
if [ -d data-branch/.git ]; then git -C data-branch pull --quiet
else git clone --quiet --branch data --single-branch https://github.com/rislam21/winter-navigation-ice.git data-branch; fi
echo "Done: $(find data-branch/data/ais -name '*.parquet' | wc -l) position files in data-branch/data"
