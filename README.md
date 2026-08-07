# logrot-cli

Gzip nginx access logs once they pass a size threshold, then keep the newest few archives.

```sh
python -m logrot.cli --dir /var/log/nginx --max-bytes 10485760 --keep 7
```

Source: https://github.com/he-blue-android/logrot-cli
