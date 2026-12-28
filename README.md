# VailerFootball

**[הורדה ל־Windows](https://github.com/niv-try/VailerFootball/releases/latest/download/VailerFootball-Setup.exe)** · המשחק מתעדכן לבד.

- `game/` המשחק עצמו. `desktop/` ההתקנה והבנייה.
- פרסום גרסה: מעלים את `version` ב־`game/package.json` ודוחפים ל־`main`. הגרסה נבנית, נבדקת על Windows ומתפרסמת, והמשחק מתעדכן אצל כולם בהפעלה הבאה.
- מחליפים Electron ב־`desktop/deps.json`? מעלים גם את המספר ב־`desktop/runtime.json`, כדי שהמתקין ירוץ לבד אצל כולם.
