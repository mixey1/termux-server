#!/bin/sh
# Сервис FileBrowser (HTTPS веб-файловый менеджер)
exec /data/data/com.termux/files/usr/bin/filebrowser --address 0.0.0.0 --port 8443 --cert /data/data/com.termux/files/home/.filebrowser/tls.crt --key /data/data/com.termux/files/home/.filebrowser/tls.key
