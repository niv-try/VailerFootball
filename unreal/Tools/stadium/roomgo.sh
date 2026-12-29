# room: PROPS=1 (shirt, boot, faces), HEAD=1 (moving faces in the materials), MAT=all|floor,..., CODE=1, then pictures: roomgo.sh TAG "wide@30,..." 
cd "/c/Users/liamm/Documents/Unreal Projects/VailerMatch"; ps() { powershell -NoProfile -ExecutionPolicy Bypass -File "$@"; }
F='FAILED|DID NOT|rror|took|DONE|short|not started|stat M_|face|SM_'
[ -n "$PROPS" ] && ps Tools/players/run.ps1 -Py props.py -Tag props -Max 300 $([ "$PROPS" = faces ] && echo -Extra -VFFaces) 2>&1 | grep -E "$F" | cut -c1-520
[ -n "$HEAD" ] && ps Tools/players/run.ps1 -Py materials.py -Tag kit -Max 300 -Extra "-VFOnly=skin,eyes" 2>&1 | grep -E "$F" | cut -c1-400
[ -n "$MAT" ] && ps Tools/players/run.ps1 -Py ../stadium/room.py -Tag room -Max 300 $([ "$MAT" != all ] && echo -Extra -VFOnly=$MAT) 2>&1 | grep -E "$F" | cut -c1-600
[ -n "$CODE" ] && { r=$(ps Tools/build.ps1 -CodeOnly 2>&1 | grep -E "error|Result" | cut -c1-300 | head -12); echo "$r"; [[ "$r" == *Succeeded* ]] || exit 1; }
[ -z "$2" ] && exit
export SCRIPT=room.mjs XTRA="-dpcvars=r.PSOPrecaching=0,r.PSOPrecache.GlobalShaders=0,r.PSOPrecache.Components=0,r.Streaming.PoolSize=350,r.SkinCache.SceneMemoryLimitInMB=96" RES="${RES:--ResX=1280 -ResY=720}" LITE=1 FEW=1
ps Tools/players/view/studio.ps1 -Tag $1 -Recs room -Views "$2" -Extra "$XTRA" -Max ${3:-110} 2>&1 | tail -20 | cut -c1-300; cat Saved/Review/players/work/studio.txt | head -5; grep -h "LogVFRoom" Saved/Logs/studio-$1.log | cut -c1-240 | tail -5
