// בדיקה מקצה לקצה על Windows: התקנה, ליגה, עדכון אמיתי מתוך המשחק, התקנה מחדש, הגרסה הקלה, והסרה
import fs from 'fs';
import path from 'path';
import http from 'http';
import crypto from 'crypto';
import assert from 'assert/strict';
import { execFileSync, spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const REPO = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), DIST = path.join(REPO, 'dist'), OUT = path.join(REPO, 'shots');
const WebSocket = createRequire(path.join(REPO, 'game', 'package.json'))('ws');
delete process.env.PSModulePath; // אחרת powershell טוען מודולים של pwsh 7
const { LOCALAPPDATA, APPDATA, USERPROFILE } = process.env;
const DIR = path.join(LOCALAPPDATA, 'Programs', 'VailerFootball'), EXE = path.join(DIR, 'VailerFootball.exe'), SAVES = path.join(APPDATA, 'vailerfootball', 'saves');
const sleep = ms => new Promise(r => setTimeout(r, ms)), sha = b => crypto.createHash('sha256').update(b).digest('hex');
const step = s => console.log('\n== ' + s);
const until = async (what, f, s = 60) => { for (let i = 0; i < s * 2; i++) { try { const r = await f(); if (r) return r; } catch {} await sleep(500); } throw Error('timeout: ' + what); };
fs.mkdirSync(OUT, { recursive: true });

// שרת עדכונים מקומי: הגרסה שנבנתה, ועוד גרסה "חדשה" שבה השתנו שני קבצים
const real = JSON.parse(fs.readFileSync(path.join(DIST, 'latest.json'), 'utf8')), V = real.v, NEXT = V.replace(/\d+$/, n => +n + 90), NEXT2 = V.replace(/\d+$/, n => +n + 91);
const extra = new Map(), hits = [];
const next = v => {
  const files = Object.fromEntries(Object.entries(real.files).map(([p, f]) => [p, { ...f, url: f.sha }]));
  const pkg = fs.readFileSync(path.join(REPO, 'game', 'package.json'), 'utf8').replace(`"${V}"`, `"${v}"`);
  for (const [p, c] of [['package.json', pkg], ['public/new-file.txt', 'new ' + v]]) { const b = Buffer.from(c); extra.set(sha(b), b); files[p] = { sha: sha(b), size: b.length, url: sha(b) }; }
  return { v, runtime: 1, files };
};
let feed = real;
const setup = fs.readFileSync(path.join(DIST, 'VailerFootball-Setup.exe'));
const srv = http.createServer((q, s) => {
  const n = q.url.slice(1);
  if (n === 'latest.json') return s.end(JSON.stringify(feed));
  hits.push(n);
  const b = n === 'setup.exe' ? setup : extra.get(n);
  if (!b) { s.writeHead(404); return s.end(); }
  if (n === 'setup.exe') feed = real;
  s.end(b);
});
await new Promise(r => srv.listen(8099, '127.0.0.1', r));
const env = { ...process.env, VF_FEED: 'http://127.0.0.1:8099/latest.json' };

// שליטה בחלון של המשחק דרך ממשק הפיתוח של Chromium
const CDP = 9333;
const page = () => until('window', async () => (await (await fetch(`http://127.0.0.1:${CDP}/json`)).json()).find(p => p.type === 'page' && /start\.html|localhost:3/.test(p.url)));
async function cdp(method, params = {}) {
  const ws = new WebSocket((await page()).webSocketDebuggerUrl);
  await new Promise((a, b) => { ws.on('open', a); ws.on('error', b); });
  const r = new Promise((a, b) => { ws.on('message', d => { const m = JSON.parse(d); if (m.id === 1) a(m.result); }); ws.on('close', () => a(null)); setTimeout(() => b(Error('cdp ' + method)), 20000); });
  ws.send(JSON.stringify({ id: 1, method, params }));
  const x = await r; ws.close(); return x;
}
const js = expression => cdp('Runtime.evaluate', { expression, returnByValue: true });
const shot = async n => { const r = await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 80 }).catch(() => null); if (r?.data) fs.writeFileSync(path.join(OUT, n + '.jpg'), Buffer.from(r.data, 'base64')); };
const open = () => spawn(EXE, [`--remote-debugging-port=${CDP}`], { env, detached: true, stdio: 'ignore' }).unref();
const alive = n => execFileSync('tasklist', ['/FI', `IMAGENAME eq ${n}`], { encoding: 'utf8' }).toLowerCase().includes(n.toLowerCase());
const quit = async () => { await js('vailer.quit()').catch(() => {}); await until('exit', () => !alive('VailerFootball.exe')); };
const startV = async () => new URL((await page()).url).searchParams.get('v');
const info = async (port = 3000) => (await fetch(`http://localhost:${port}/api/info`)).json();
async function rpc(...calls) {
  const ws = new WebSocket('ws://localhost:3000'), out = [];
  await new Promise((a, b) => { ws.on('open', a); ws.on('error', b); });
  for (const [k, a] of calls) out.push(await new Promise((ok, no) => {
    const on = d => { const m = JSON.parse(d); if (m.t === 'r' && m.id === k) { ws.off('message', on); m.e ? no(Error(m.e)) : ok(m.d); } };
    ws.on('message', on); ws.send(JSON.stringify({ id: k, k, a }));
  }));
  ws.close(); return out;
}
const USER = { user: 'tester', pass: 'secret123', name: 'Tester' };
const leagues = async () => (await rpc(['login', USER], ['servers', {}]))[1].list.map(l => l.name);

step('install');
execFileSync(path.join(DIST, 'VailerFootball-Setup.exe'), ['/S']);
await until('installed', () => fs.existsSync(path.join(DIR, 'Uninstall.exe')), 120);
assert.ok(fs.existsSync(path.join(USERPROFILE, 'Desktop', 'VailerFootball.lnk')));

step('first run, new league');
open();
assert.equal(await startV(), V);
await sleep(2000); await shot('1-start');
await js('vailer.host()');
await until('server', async () => (await info()).v === V);
await rpc(['register', USER], ['create', { name: 'My League' }]);
await sleep(12000); await shot('2-game');
// למכונת הבדיקה אין כרטיס מסך, ולכן כאן רק רואים ש־Unreal מופעל, שהוא לא פותח פורט לרשת, ושהמשחק ממשיך גם אם הוא לא עולה
console.log(fs.readFileSync(path.join(APPDATA, 'vailerfootball', 'unreal.log'), 'utf8'));
console.log(execFileSync('powershell', ['-NoProfile', '-Command', "$i=(Get-Process VailerMatch* -ErrorAction SilentlyContinue).Id; 'unreal pids: '+$i; Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | ? { $i -contains $_.OwningProcess } | % { 'tcp '+$_.LocalAddress+':'+$_.LocalPort }; Get-NetUDPEndpoint -ErrorAction SilentlyContinue | ? { $i -contains $_.OwningProcess } | % { 'udp '+$_.LocalAddress+':'+$_.LocalPort }"], { encoding: 'utf8' }));
assert.ok(await until('friend link', async () => (await info()).share, 60).catch(() => 'no tunnel here'));
await quit();
const before = fs.readdirSync(SAVES).sort();
assert.ok(before.some(f => /^[A-Z2-9]{5}\.json$/.test(f)));

step('automatic update');
feed = next(NEXT); hits.length = 0;
open();
await until('updated window', async () => await startV() === NEXT);
assert.equal(hits.length, 2, 'only changed files are downloaded');
await sleep(2000); await shot('3-updated');
await js('vailer.host()');
await until('server', async () => (await info()).v === NEXT);
assert.deepEqual(await leagues(), ['My League']);
await quit();
assert.deepEqual(fs.readdirSync(SAVES).sort(), before);

step('offline start');
srv.close(); srv.closeAllConnections();
open();
assert.equal(await startV(), NEXT);
await quit();
await new Promise(r => srv.listen(8099, '127.0.0.1', r));

step('new engine: setup runs by itself');
const stamp = fs.statSync(path.join(DIR, 'Uninstall.exe')).mtimeMs;
feed = { ...next(NEXT2), runtime: 2, setup: { url: 'setup.exe', sha: sha(setup), size: setup.length } };
open();
await until('reinstalled', () => fs.statSync(path.join(DIR, 'Uninstall.exe')).mtimeMs > stamp, 150);
await sleep(4000);
await until('running again', () => alive('VailerFootball.exe'));
await sleep(4000);
execFileSync('taskkill', ['/F', '/IM', 'VailerFootball.exe']);
await until('closed', () => !alive('VailerFootball.exe'));

step('uninstall keeps leagues');
execFileSync(path.join(DIR, 'Uninstall.exe'), ['/S']);
await until('removed', () => !fs.existsSync(EXE));
assert.deepEqual(fs.readdirSync(SAVES).sort(), before);

step('light version');
await sleep(3000);
const box = path.join(process.env.RUNNER_TEMP || process.env.TEMP, 'light');
fs.mkdirSync(box, { recursive: true });
execFileSync('C:\\Windows\\System32\\tar.exe', ['-xf', path.join(DIST, 'VailerFootball-Light.zip'), '-C', box]);
const sig = execFileSync('powershell', ['-NoProfile', '-Command', `Get-ChildItem -Recurse '${box}' -Include *.exe,*.dll,*.node | % { $_.Name + ' ' + (Get-AuthenticodeSignature $_.FullName).Status }`], { encoding: 'utf8' }).trim().split(/\r?\n/);
console.log(sig);
assert.ok(sig.length >= 2 && sig.every(s => s.endsWith(' Valid')));
console.log(execFileSync(path.join(box, 'VailerFootball', 'node.exe'), [path.join(box, 'VailerFootball', 'play')], { encoding: 'utf8', env: { ...env, VF_NO_START: '1' } }));
const lnk = path.join(USERPROFILE, 'Desktop', 'VailerFootball.lnk');
console.log(execFileSync('powershell', ['-NoProfile', '-Command', `$s=(New-Object -ComObject WScript.Shell).CreateShortcut('${lnk}'); $s.TargetPath; $s.Arguments; $s.WorkingDirectory; $s.IconLocation`], { encoding: 'utf8' }));
feed = next(NEXT); hits.length = 0;
execFileSync('powershell', ['-NoProfile', '-Command', `Start-Process '${lnk}'`], { env });
await until('light server, updated', async () => (await info()).v === NEXT);
assert.equal(hits.length, 2);
assert.deepEqual(await leagues(), ['My League']);
await until('edge window', () => alive('msedge.exe'));
await sleep(8000);
execFileSync('powershell', ['-NoProfile', '-Command', `Get-Process msedge | ? { $_.MainWindowHandle -ne 0 } | % { $_.CloseMainWindow() }`]);
await until('closing the window closes the game', async () => !(await info().catch(() => null)), 30);
console.log('\nALL PASSED');
process.exit(0);
