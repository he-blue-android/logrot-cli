# logrot-cli

Rotates nginx access logs by size: gzip the closed file, truncate the source, keep the
newest N archives. Every rotation lands in a sqlite table, and `--report` dumps that
table as CSV.

```sh
python -m logrot.cli --dir /var/log/nginx --max-bytes 10485760 --keep 7
python -m logrot.cli --dir /var/log/nginx --report rotations.csv
```

Archives are named `<log>.<utc-stamp>.<NNN>.gz`; `--keep` counts those files per log
and deletes the oldest first.

Tests:

```sh
python -m unittest discover -s tests
```

Source: https://github.com/he-blue-android/logrot-cli
