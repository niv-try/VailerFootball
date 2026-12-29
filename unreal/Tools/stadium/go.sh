cd "/c/Users/liamm/Documents/Unreal Projects/VailerMatch"
ps() { powershell -NoProfile -ExecutionPolicy Bypass -File "$@"; }
[ -n "$CODE" ] && { r=$(ps Tools/build.ps1 -CodeOnly 2>&1 | grep -E "error|Result" | cut -c1-300 | head -12); echo "$r"; [[ "$r" == *Succeeded* ]] || exit 1; }
[ -n "$MAT" ] && { ps Tools/players/run.ps1 -Py ../stadium/mats.py -Tag gr -Max 400 -Extra "-NoMetaHumanAccountPortalLoginFallback -VFOnly=$MAT" 2>&1 | grep -E "FAILED|DID NOT|rror|took|DONE|short|not started|stat M_" | cut -c1-600; }
[ -n "$KIT" ] && { ps Tools/players/run.ps1 -Py materials.py -Tag kit -Max 300 -Extra "-NoMetaHumanAccountPortalLoginFallback -VFOnly=$KIT" 2>&1 | grep -E "FAILED|DID NOT|rror|took|DONE|short|not started|stat M_" | cut -c1-600; }
[ -z "$3" ] && exit
SETTLE=${SETTLE:-2500} ps Tools/players/view/studio.ps1 -Tag $1 -Recs $2 -Views $3 ${XTRA:+-Extra "$XTRA"} -Max ${4:-150} 2>&1 | tail -${TAIL:-14} | cut -c1-400
