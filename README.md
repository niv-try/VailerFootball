<div dir="rtl">

# VailerFootball

### [⬇ הורדה ל־Windows](https://github.com/niv-try/VailerFootball/releases/latest/download/VailerFootball-Setup.exe)

פותחים את הקובץ שירד, והמשחק עולה. מכאן הוא מתעדכן לבד. ליגות שכבר יש במחשב ממשיכות מאותו מקום.

**Windows מציג חלון כחול?** זה קורה פעם אחת, כי המשחק לא חתום בחתימה מסחרית. לוחצים More info (מידע נוסף) ואז Run anyway (הפעל בכל זאת).

**כתוב ש"בקרת אפליקציות חכמה" חסמה את המשחק?** לא מכבים את ההגנה. מורידים את [הגרסה הקלה](https://github.com/niv-try/VailerFootball/releases/latest/download/VailerFootball-Light.zip):

1. לחיצה ימנית על הקובץ שירד, ואז "חלץ הכול".
2. בתיקייה שנפתחה גוררים את play על node.exe ומשחררים.
3. המשחק נפתח, ובשולחן העבודה מופיע הסמל שלו. מעכשיו פותחים משם, וגם הגרסה הזאת מתעדכנת לבד.

---

למי שעובד על הקוד: `game/` המשחק, `desktop/` ההתקנה והבנייה. מעלים את `version` ב־`game/package.json` ודוחפים ל־`main`: הגרסה נבנית ונבדקת על Windows. כדי לפרסם מפעילים ידנית את release עם publish. אם מחליפים Electron ב־`desktop/deps.json`, מעלים גם את המספר ב־`desktop/runtime.json`.

</div>
