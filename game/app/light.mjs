// הגרסה הקלה: node.exe החתום מריץ את השרת, והמשחק נפתח בחלון נקי של Edge. אותן ליגות ואותם עדכונים כמו בתוכנה.
import path from 'path';
import fs from 'fs';
import os from 'os';
import net from 'net';
import { spawn } from 'child_process';
import { EventEmitter } from 'events';
import { fileURLToPath, pathToFileURL } from 'url';
import update from './update.cjs';

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const WIN = process.platform === 'win32';
const DATA = process.env.VF_DATA || path.join(process.env.APPDATA || os.homedir(), 'vailerfootball');
const FIRST = +process.env.VF_PORT || 3000;
const say = s => console.log('  ' + s);

// חלון של Edge בלי שורת כתובת. פרופיל נפרד, כדי שנדע מתי החלון נסגר
function show(url) {
  if (!WIN || process.env.VF_NO_WINDOW) return null;
  const edge = [process.env['ProgramFiles(x86)'], process.env.ProgramFiles].filter(Boolean).map(d => path.join(d, 'Microsoft', 'Edge', 'Application', 'msedge.exe')).find(f => fs.existsSync(f));
  const p = edge
    ? spawn(edge, ['--app=' + url, '--user-data-dir=' + path.join(update.HOME, 'window'), '--start-fullscreen', '--no-first-run', '--no-default-browser-check', '--hide-crash-restore-bubble', '--disable-background-mode', '--autoplay-policy=no-user-gesture-required', '--force_high_performance_gpu', '--ignore-gpu-blocklist'], { stdio: 'ignore' })
    : spawn('cmd', ['/c', 'start', '', url], { stdio: 'ignore', windowsHide: true });
  p.on('error', () => say('Open this address in your browser: ' + url));
  return edge ? p : null;
}

// פורט תפוס: אם זה המשחק עצמו, לא מפעילים שרת שני על אותן שמירות
async function running(port) {
  try {
    const r = await fetch(`http://localhost:${port}/api/info`, { signal: AbortSignal.timeout(1500) });
    return !!(await r.json()).v;
  } catch {
    return false;
  }
}
const free = port => new Promise(ok => {
  const s = net.createServer();
  s.once('error', () => ok(false));
  s.listen(port, '127.0.0.1', () => s.close(() => ok(true)));
});

export async function main({ updated = false } = {}) {
  let port = FIRST;
  for (; port < FIRST + 50; port++) {
    if (await running(port)) {
      show(`http://localhost:${port}/`);
      await new Promise(r => setTimeout(r, 1500));
      process.exit(0);
    }
    if (await free(port)) break;
  }

  fs.mkdirSync(DATA, { recursive: true });
  if (!updated) {
    say('Checking for updates...');
    let last = -1;
    const progress = (p, n) => { const c = Math.floor(p * 10) * 10; if (n && c !== last) say(`Updating... ${last = c}%`); };
    const log = x => { try { fs.appendFileSync(path.join(DATA, 'update.log'), new Date().toISOString() + ' ' + x + '\n'); } catch {} };
    if (await update.run({ root: ROOT, data: DATA, progress, log }) === 'restart') {
      const next = await import(pathToFileURL(path.join(global.vfPick(), 'app', 'light.mjs')).href);
      return next.main({ updated: true });
    }
  }

  const saves = path.join(DATA, 'saves');
  fs.mkdirSync(saves, { recursive: true });
  Object.assign(process.env, { PORT: String(port), BIND: '127.0.0.1', SAVES: saves });

  // סגירת החלון או Ctrl+C: השרת שומר את הליגות ואז נסגר, כמו בתוכנה
  process.parentPort = new EventEmitter();
  let bye = false;
  const quit = () => { if (bye) return; bye = true; process.parentPort.emit('message', 'quit'); };
  for (const s of ['SIGINT', 'SIGHUP', 'SIGTERM']) process.on(s, quit);
  // בלי קישור לחברים עדיין אפשר לשחק במחשב הזה
  process.on('uncaughtException', e => {
    if (String(e.syscall).startsWith('spawn')) return say('The link for friends could not start: ' + e.message);
    console.error(e);
    process.exit(1);
  });

  const tunnel = path.join(ROOT, 'bin', WIN ? 'cloudflared.exe' : 'cloudflared');
  if (fs.existsSync(tunnel)) process.argv.push('--tunnel', tunnel);
  await import('../server/index.js');
  for (let i = 0; i < 80 && !await running(port); i++) await new Promise(r => setTimeout(r, 125));
  update.ok(ROOT);
  say('Keep this window open while you play. Closing it closes the game.');
  const began = Date.now();
  // אם Edge העביר את החלון לתהליך אחר, הוא נסגר מיד. במקרה כזה המשחק נשאר פתוח עד שסוגרים את החלון הזה
  show(`http://localhost:${port}/`)?.once('exit', () => { if (Date.now() - began > 5000) quit(); });
}
