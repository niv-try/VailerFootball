// גוררים את התיקייה play על node.exe פעם אחת: המשחק מועתק למחשב, נוצר סמל בשולחן העבודה, והמשחק נפתח.
// בלי קובץ הפעלה לא חתום, ולכן Smart App Control לא צריך להיות כבוי.
const fs = require('fs');
const path = require('path');
const { spawn, spawnSync } = require('child_process');
const { lnk } = require('./lnk.cjs');

const local = process.env.LOCALAPPDATA;
const to = path.join(local, 'Programs', 'VailerFootball-Light');
const node = path.join(to, 'node.exe'), start = path.join(to, 'start.cjs');

console.log('\n  VailerFootball\n  Installing, one moment...');
fs.mkdirSync(to, { recursive: true });
try {
  fs.copyFileSync(process.execPath, node);
} catch (e) {
  if (!fs.existsSync(node)) throw e; // המשחק פתוח עכשיו: משאירים את node הקיים
}
fs.cpSync(__dirname, to, { recursive: true, force: true });

// שולחן העבודה יכול להיות בתוך OneDrive ועם שם בעברית, ולכן הנתיב חוזר כמספרים ולא כטקסט
function folder(name, fallback) {
  const k = 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Shell Folders';
  const r = spawnSync('powershell', ['-NoProfile', '-Command', `$p=(Get-ItemProperty '${k}').'${name}'; ([int[]][char[]]$p) -join ','`], { encoding: 'latin1', windowsHide: true });
  const p = /^[\d,]+$/.test((r.stdout || '').trim()) ? String.fromCharCode(...r.stdout.trim().split(',').map(Number)) : '';
  return p && fs.existsSync(p) ? p : fallback;
}
const link = lnk({ target: node, args: `"${start}"`, cwd: to, icon: path.join(to, 'icon.ico'), minimized: true });
for (const d of [folder('Desktop', path.join(process.env.USERPROFILE, 'Desktop')), folder('Programs', path.join(process.env.APPDATA, 'Microsoft', 'Windows', 'Start Menu', 'Programs'))]) {
  try { fs.writeFileSync(path.join(d, 'VailerFootball.lnk'), link); console.log('  Shortcut: ' + d); } catch (e) { console.log('  ' + e.message); }
}
if (process.env.VF_NO_START) process.exit(0);
// החלון השחור של node נפתח ממוזער, כמו מהסמל
spawn('cmd', ['/d', '/s', '/c', `"start "VailerFootball" /min "${node}" "${start}""`], { cwd: to, stdio: 'ignore', windowsHide: true, windowsVerbatimArguments: true }).unref();
console.log('  Done. From now on, open the game from the VailerFootball icon on the desktop.');
setTimeout(() => process.exit(0), 4000);
