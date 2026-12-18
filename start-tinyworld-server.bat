@echo off
rem Starts the TinyWorld local server on http://127.0.0.1:8765 (close this window to stop it)
rem server.py also relays the few data feeds that do not let web pages read them directly
cd /d "%~dp0"
title TinyWorld server - close to stop
py server.py
