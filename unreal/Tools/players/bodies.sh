# builds the other bodies one after the other: bodies.sh 1 2 3 4
cd "/c/Users/liamm/Documents/Unreal Projects/VailerMatch"
for k in "$@"; do NEED=${NEED:-4} powershell -NoProfile -ExecutionPolicy Bypass -File Tools/players/run.ps1 -Py body.py -Tag b$k -Max 300 -Extra "-NoMetaHumanAccountPortalLoginFallback -VFKind=$k" 2>&1 | grep -E "took|short|Error|FAILED|DONE|not started|SKM_" | cut -c1-300; done
