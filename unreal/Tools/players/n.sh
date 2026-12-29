#!/bin/sh
# node script.mjs args, with the engine that ships in the game
ELECTRON_RUN_AS_NODE=1 "../VailerTrial/VailerFootball/VailerFootball.exe" "$@" 2>&1 | cut -c1-400 | head -${LINES_MAX:-60}
