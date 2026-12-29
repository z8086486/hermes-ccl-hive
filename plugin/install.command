#!/bin/bash
set -eu
cd "$(dirname "$0")"
runtime="/Applications/Hermes Agent.app/Contents/Resources/agent-payload/venv/bin/python"
if [[ ! -x "$runtime" ]];then echo "Install Hermes Agent Desktop in Applications first."; exit 1;fi
"$runtime" install.py
echo 'Restart Hermes Agent Desktop and the gateway to finish.'
