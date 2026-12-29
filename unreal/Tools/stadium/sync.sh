cd "/c/Users/liamm/Documents/Unreal Projects/VailerMatch"; C=Saved/Review/changed
cp -r Source/VailerMatch/. $C/Source/VailerMatch/; cp Config/*.ini $C/Config/; mkdir -p $C/Tools/stadium $C/Tools/players/view
cp Tools/*.ps1 Tools/*.py $C/Tools/ 2>/dev/null; cp Tools/stadium/*.* $C/Tools/stadium/; cp Tools/players/*.py Tools/players/*.ps1 $C/Tools/players/; cp Tools/players/view/*.mjs Tools/players/view/*.ps1 $C/Tools/players/view/
