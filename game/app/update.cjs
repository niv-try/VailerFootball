// עדכון אוטומטי. כל גרסה יושבת בתיקייה משלה, ומורידים רק קבצים שהשתנו.
// הקובץ הזה רץ גם בתוך התוכנה וגם ב־node רגיל (הגרסה הקלה), ולכן אין בו תלות ב־Electron.
const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { pipeline } = require('stream/promises');
const { Readable } = require('stream');

const FEED = process.env.VF_FEED || 'https://github.com/niv-try/VailerFootball/releases/latest/download/latest.json';
const HOME = process.env.VF_HOME || path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), '.local', 'share'), 'VailerFootball');
const VERSIONS = path.join(HOME, 'versions');
const STATE = path.join(HOME, 'state.json');
const BLOCKING = 80e6; // עד הגודל הזה מחכים לעדכון לפני שהמשחק נפתח. מעבר לזה הוא יורד ברקע

const readJson = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return null; } };
function writeJson(f, o) {
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f + '.tmp', JSON.stringify(o));
  fs.renameSync(f + '.tmp', f);
}
const state = () => readJson(STATE) || {};
const setState = o => writeJson(STATE, { ...state(), ...o });

const newer = (a, b) => {
  const x = String(a).split('.').map(Number), y = String(b).split('.').map(Number);
  for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0);
  return false;
};

async function sha(f) {
  const h = crypto.createHash('sha256');
  await pipeline(fs.createReadStream(f), h);
  return h.digest('hex');
}

// מה שמגיע מהרשת קובע שמות של קבצים, אז לא מאפשרים לצאת מתיקיית הגרסה
const safe = p => /^[\w@.\-]+(\/[\w@.\-]+)*$/.test(p) && !p.split('/').some(s => /^\.+$/.test(s));
function valid(m) {
  if (!m || !/^\d+\.\d+\.\d+$/.test(m.v) || !m.files || !m.files['app/main.cjs'] || !m.files['package.json']) return false;
  return Object.entries(m.files).every(([p, f]) => safe(p) && /^[0-9a-f]{64}$/.test(f.sha) && f.size >= 0 && typeof f.url === 'string');
}

async function check(ms = 4000) {
  const r = await fetch(FEED, { signal: AbortSignal.timeout(ms), cache: 'no-store' });
  if (!r.ok) throw Error('feed ' + r.status);
  const m = await r.json();
  if (!valid(m)) throw Error('bad feed');
  return m;
}

// הורדה עם ניסיונות חוזרים, והמשך מאותו מקום אם החיבור נפל
async function download(f, to, got = () => {}) {
  fs.mkdirSync(path.dirname(to), { recursive: true });
  const part = to + '.part';
  for (let i = 0; ; i++) {
    let have = fs.existsSync(part) ? fs.statSync(part).size : 0;
    if (have > f.size) { fs.rmSync(part); have = 0; }
    try {
      if (have < f.size || !f.size) {
        const stall = new AbortController();
        let t = setTimeout(() => stall.abort(), 30000);
        try {
          const r = await fetch(new URL(f.url, FEED), { headers: have ? { range: `bytes=${have}-` } : {}, signal: stall.signal });
          if (!r.ok) throw Error('http ' + r.status);
          if (have && r.status !== 206) have = 0;
          got(have);
          const src = Readable.fromWeb(r.body);
          src.on('data', d => { got(d.length); clearTimeout(t); t = setTimeout(() => stall.abort(), 30000); });
          await pipeline(src, fs.createWriteStream(part, { flags: have ? 'a' : 'w' }));
        } finally { clearTimeout(t); }
      }
      if (await sha(part) !== f.sha) { fs.rmSync(part, { force: true }); throw Error('hash mismatch ' + f.url); }
      fs.renameSync(part, to);
      return;
    } catch (e) {
      if (i >= 3) throw e;
      await new Promise(r => setTimeout(r, 500 * 2 ** i));
    }
  }
}

// גרסה שלמה מזוהה לפי files.json, שנכתב אחרון. הורדה שנקטעה פשוט ממשיכה בפעם הבאה
let busy = null; // גרסה שיורדת ברגע זה, כדי שהניקוי לא ימחק אותה
async function install(m, root, progress = () => {}) {
  busy = m.v;
  const dir = path.join(VERSIONS, m.v);
  const mine = readJson(path.join(root, 'files.json')) || {};
  const bySha = new Map(Object.entries(mine).map(([p, s]) => [s, path.join(root, ...p.split('/'))]));
  const todo = [];
  fs.rmSync(path.join(dir, 'files.json'), { force: true });
  for (const [p, f] of Object.entries(m.files)) {
    const to = path.join(dir, ...p.split('/'));
    if (fs.existsSync(to) && await sha(to) === f.sha) continue;
    const from = bySha.get(f.sha);
    if (from && fs.existsSync(from)) {
      fs.mkdirSync(path.dirname(to), { recursive: true });
      fs.rmSync(to, { force: true });
      // בין גרסאות שהתעדכנו מספיק קישור, כדי ש־Unreal לא יועתק מחדש בכל עדכון. מתיקיית ההתקנה מעתיקים, כי המתקין כותב עליה
      const linked = root.startsWith(VERSIONS + path.sep);
      try { if (!linked) throw 0; fs.linkSync(from, to); } catch { fs.copyFileSync(from, to); }
      if (await sha(to) === f.sha) continue;
      fs.rmSync(to, { force: true });
    }
    todo.push([f, to]);
  }
  const total = todo.reduce((a, [f]) => a + f.size, 0);
  let done = 0;
  const tick = n => { done += n; progress(Math.min(1, total ? done / total : 1), total); };
  tick(0);
  const queue = todo.slice();
  await Promise.all(Array.from({ length: 6 }, async () => { for (let x; (x = queue.shift());) await download(x[0], x[1], tick); }));
  writeJson(path.join(dir, 'files.json'), Object.fromEntries(Object.entries(m.files).map(([p, f]) => [p, f.sha])));
  return { files: todo.length, bytes: total };
}

const cost = (m, root) => {
  const have = new Set(Object.values(readJson(path.join(root, 'files.json')) || {}));
  return Object.values(m.files).reduce((a, f) => a + (have.has(f.sha) ? 0 : f.size), 0);
};

// לפני כל מעבר גרסה: עותק של הליגות והמשתמשים. נשמרים שלושת האחרונים
function backup(data, from) {
  const saves = path.join(data, 'saves');
  if (!fs.existsSync(saves)) return;
  const all = path.join(data, 'backups');
  fs.cpSync(saves, path.join(all, `${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}_${from}`), { recursive: true });
  for (const d of fs.readdirSync(all).sort().slice(0, -3)) fs.rmSync(path.join(all, d), { recursive: true, force: true });
}

function tidy(keep) {
  let all = [];
  try { all = fs.readdirSync(VERSIONS); } catch {}
  for (const d of all) if (!keep.includes(d)) try { fs.rmSync(path.join(VERSIONS, d), { recursive: true, force: true }); } catch {}
}

/**
 * root: התיקייה של הגרסה שרצה עכשיו. data: איפה הליגות. runtime: מספר המנוע המותקן, או null בגרסה הקלה.
 * מחזיר 'restart' (יש גרסה חדשה מוכנה), {setup} (צריך להריץ מתקין), או null (ממשיכים רגיל).
 */
async function run({ root, data, runtime = null, progress = () => {}, log = () => {} }) {
  const cur = readJson(path.join(root, 'package.json')).version;
  try {
    const m = await check();
    if (!newer(m.v, cur) || state().bad === m.v) return null;
    // הגרסה הקלה לא מקבלת חלקים שדורשים קובץ הפעלה לא חתום, כמו תצוגת Unreal
    if (runtime === null) m.files = Object.fromEntries(Object.entries(m.files).filter(([, f]) => !f.full));
    if (runtime !== null && m.runtime > runtime) {
      if (!m.setup || !/^[0-9a-f]{64}$/.test(m.setup.sha)) return null;
      // מתקין שרץ פעמיים ולא החליף את המנוע לא ירוץ שוב, כדי שהמשחק תמיד ייפתח
      const was = state().setup, n = was?.v === m.v ? was.n : 0;
      if (n >= 2) return null;
      const exe = path.join(HOME, `setup-${m.v}.exe`);
      let done = 0;
      if (!fs.existsSync(exe) || await sha(exe) !== m.setup.sha) await download(m.setup, exe, n => progress((done += n) / m.setup.size, m.setup.size));
      backup(data, cur);
      setState({ setup: { v: m.v, n: n + 1 } });
      return { setup: exe };
    }
    const apply = async p => {
      const r = await install(m, root, p);
      backup(data, cur);
      setState({ cur: m.v, prev: cur, tries: 0 });
      log(`updated ${cur} -> ${m.v}: ${r.files} files, ${r.bytes} bytes`);
      return 'restart';
    };
    if (cost(m, root) > BLOCKING) { apply(() => {}).catch(e => log('update: ' + e.message)); return null; }
    return await apply(progress);
  } catch (e) {
    log('update: ' + e.message);
    return null;
  }
}

// הגרסה עלתה כמו שצריך: מפסיקים לספור ניסיונות ומוחקים גרסאות ישנות ומתקינים שכבר רצו
function ok(root) {
  const s = state(), v = readJson(path.join(root, 'package.json')).version;
  if (s.cur === v && s.tries) setState({ tries: 0 });
  tidy([v, s.cur, s.prev, busy]);
  try { for (const f of fs.readdirSync(HOME)) if (/^setup-.*\.exe$/.test(f)) fs.rmSync(path.join(HOME, f), { force: true }); } catch {}
}

module.exports = { run, ok, check, install, download, newer, valid, HOME };
