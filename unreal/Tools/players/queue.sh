# queue.sh NAME NEED(GB) MINUTES command... : waits until that much memory is free, runs the command, and tries again when it had to stop for memory
cd "/c/Users/liamm/Documents/Unreal Projects/VailerMatch"; N=$1; G=$2; L=$(( $(date +%s) + $3*60 )); shift 3
room(){ powershell -NoProfile -ExecutionPolicy Bypass -Command ". Tools/players/room.ps1; [int]((Get-Room)*10)"; }
until mkdir Saved/unreal.lock 2>/dev/null; do [ $(date +%s) -gt $L ] && { echo "$N: another job held the lock"; exit 1; }; sleep 5; done
trap 'rmdir Saved/unreal.lock' EXIT
while [ $(date +%s) -lt $L ]; do
 if [ "$(room)" -ge $((G*10)) ]; then r=$("$@" 2>&1); if ! grep -qE "ran short|not started" <<<"$r"; then echo "== $N $(date +%H:%M)"; echo "$r"; exit; fi; echo "$N $(date +%H:%M): stopped for memory"; fi
 sleep 15
done; echo "== $N: gave up, never enough memory (now $(room)/10 GB)"
