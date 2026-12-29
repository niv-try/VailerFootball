# par.sh SECONDS job job ... ; job = file.py|tag|extra. Runs them side by side (at most 3), prints only what matters
cd "/c/Users/liamm/Documents/Unreal Projects/VailerMatch"; X=$1; shift; J=$(printf "'%s'," "$@"); J=${J%,}
powershell -NoProfile -ExecutionPolicy Bypass -Command "& '.\Tools\players\par.ps1' -Jobs $J -Max $X" 2>&1 | grep -E "===|free|FAILED|DID NOT|rror|took|DONE|short|boot parts|stat M_(Kit|Turf|Blade)|WRONG" | cut -c1-900
