// בונה גרסה להפצה: מתקין, גרסה קלה, וקובץ העדכון. שימוש: node desktop/build.mjs [latest.json של הגרסה הקודמת]
import fs from 'fs';
import path from 'path';
import crypto from 'crypto';
import { execFileSync } from 'child_process';
import { fileURLToPath } from 'url';
import update from '../game/app/update.cjs';
import * as ResEdit from 'resedit';
import pngToIco from 'png-to-ico';

const HERE = path.dirname(fileURLToPath(import.meta.url)), REPO = path.join(HERE, '..'), GAME = path.join(REPO, 'game');
const DIST = path.join(REPO, 'dist'), CACHE = path.join(REPO, '.cache');
const V = JSON.parse(fs.readFileSync(path.join(GAME, 'package.json'), 'utf8')).version;
const RUNTIME = JSON.parse(fs.readFileSync(path.join(HERE, 'runtime.json'), 'utf8')).n;
const BASE = process.env.VF_BASE || 'https://github.com/niv-try/VailerFootball/releases/download';
const prev = process.argv[2] ? JSON.parse(fs.readFileSync(process.argv[2], 'utf8')) : null;
const deps = JSON.parse(fs.readFileSync(path.join(HERE, 'deps.json'), 'utf8'));
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const run = (c, a, o = {}) => execFileSync(c, a, { stdio: ['ignore', 'ignore', 'inherit'], ...o });

fs.rmSync(DIST, { recursive: true, force: true });
fs.mkdirSync(path.join(DIST, 'blobs'), { recursive: true });
fs.mkdirSync(CACHE, { recursive: true });

async function dep(name) {
  const d = deps[name], f = path.join(CACHE, d.sha);
  if (!fs.existsSync(f)) {
    // קובץ גדול יכול להגיע בחלקים, לפי הסדר (ענף packages)
    const parts = [];
    for (const u of [d.url].flat()) {
      const r = await fetch(u);
      if (!r.ok) throw Error(`${u}: ${r.status}`);
      parts.push(Buffer.from(await r.arrayBuffer()));
    }
    const b = Buffer.concat(parts);
    if (sha(b) !== d.sha) throw Error(`${name}: sha256 is ${sha(b)}`);
    fs.writeFileSync(f, b);
  }
  return f;
}
const [electron, node, cloudflared] = await Promise.all(['electron', 'node', 'cloudflared'].map(dep));

// 1. תוכן המשחק: מה שמתעדכן בכל גרסה
const game = path.join(DIST, 'game');
for (const d of ['app', 'data', 'public', 'server', 'package.json', 'node_modules/ws']) fs.cpSync(path.join(GAME, d), path.join(game, d), { recursive: true });
fs.mkdirSync(path.join(game, 'bin'));
fs.copyFileSync(cloudflared, path.join(game, 'bin', 'cloudflared.exe'));
// תצוגת Unreal, כשתהיה: zip שנרשם ב־deps.json בשם unreal. נכנסת לתוכנה המלאה בלבד
if (deps.unreal) run('unzip', ['-q', await dep('unreal'), '-d', path.join(game, 'unreal')]);
const files = {}, known = new Map(Object.values(prev?.files || {}).map(f => [f.sha, f.url]));
let fresh = 0, bytes = 0;
for (const p of fs.readdirSync(game, { recursive: true }).map(p => p.replaceAll('\\', '/')).sort()) {
  const f = path.join(game, p);
  if (!fs.statSync(f).isFile()) continue;
  const b = fs.readFileSync(f), h = sha(b);
  if (!known.has(h)) {
    fs.writeFileSync(path.join(DIST, 'blobs', h), b);
    known.set(h, `${BASE}/files-${V}/${h}`);
    fresh++; bytes += b.length;
  }
  files[p] = { sha: h, size: b.length, url: known.get(h), ...(p.startsWith('unreal/') && { full: true }) };
}
fs.writeFileSync(path.join(game, 'files.json'), JSON.stringify(Object.fromEntries(Object.entries(files).map(([p, f]) => [p, f.sha]))));

// 2. התוכנה המלאה: Electron עם השם והסמל של המשחק
const ico = path.join(DIST, 'icon.ico');
fs.writeFileSync(ico, await pngToIco(path.join(GAME, 'app', 'icon.png')));
const full = path.join(DIST, 'full');
fs.mkdirSync(full);
run('unzip', ['-q', electron, '-d', full]);
fs.rmSync(path.join(full, 'resources', 'default_app.asar'), { force: true });
for (const l of fs.readdirSync(path.join(full, 'locales'))) if (!['he.pak', 'en-US.pak'].includes(l)) fs.rmSync(path.join(full, 'locales', l));
const exe = ResEdit.NtExecutable.from(fs.readFileSync(path.join(full, 'electron.exe'))), res = ResEdit.NtExecutableResource.from(exe);
const group = ResEdit.Resource.IconGroupEntry.fromEntries(res.entries)[0];
ResEdit.Resource.IconGroupEntry.replaceIconsForResource(res.entries, group.id, group.lang, ResEdit.Data.IconFile.from(fs.readFileSync(ico)).icons.map(i => i.data));
const info = ResEdit.Resource.VersionInfo.fromEntries(res.entries)[0], lang = info.getAllLanguagesForStringValues()[0];
info.setStringValues(lang, { ProductName: 'VailerFootball', FileDescription: 'VailerFootball', CompanyName: '', InternalName: 'VailerFootball', OriginalFilename: 'VailerFootball.exe' });
info.outputToResourceEntries(res.entries);
res.outputResource(exe);
fs.writeFileSync(path.join(full, 'VailerFootball.exe'), Buffer.from(exe.generate()));
fs.rmSync(path.join(full, 'electron.exe'));
const app = path.join(full, 'resources', 'app');
fs.mkdirSync(app, { recursive: true });
// השם קובע את תיקיית הליגות (%APPDATA%\vailerfootball), אסור לשנות אותו
fs.writeFileSync(path.join(app, 'package.json'), JSON.stringify({ name: 'vailerfootball', version: V, main: 'loader.cjs', private: true }));
for (const f of ['loader.cjs', 'pick.cjs', 'runtime.json']) fs.copyFileSync(path.join(HERE, f), path.join(app, f));
fs.cpSync(game, path.join(app, 'game'), { recursive: true });
const setup = path.join(DIST, 'VailerFootball-Setup.exe');
run('makensis', ['-V2', `-DSRC=${full}`, `-DOUT=${setup}`, `-DICON=${ico}`, `-DVERSION=${V}`, path.join(HERE, 'installer.nsi')]);

// 3. הגרסה הקלה: node.exe חתום ושום קובץ הפעלה שלנו
const light = path.join(DIST, 'light', 'VailerFootball'), play = path.join(light, 'play');
fs.cpSync(path.join(HERE, 'light'), play, { recursive: true });
fs.copyFileSync(path.join(HERE, 'pick.cjs'), path.join(play, 'pick.cjs'));
fs.copyFileSync(ico, path.join(play, 'icon.ico'));
fs.cpSync(game, path.join(play, 'game'), { recursive: true, filter: f => f !== path.join(game, 'unreal') });
fs.writeFileSync(path.join(play, 'game', 'files.json'), JSON.stringify(Object.fromEntries(Object.entries(files).filter(([, f]) => !f.full).map(([p, f]) => [p, f.sha]))));
run('unzip', ['-q', '-j', node, '*/node.exe', '-d', light]);
run('zip', ['-q', '-r', '-9', path.join(DIST, 'VailerFootball-Light.zip'), 'VailerFootball'], { cwd: path.join(DIST, 'light') });

// 4. קובץ העדכון. שם קובץ שהעדכון לא מקבל, למשל עם רווח, עוצר את הבנייה כאן ולא אצל השחקנים
const s = fs.readFileSync(setup);
const feed = { v: V, runtime: RUNTIME, setup: { url: `${BASE}/v${V}/VailerFootball-Setup.exe`, sha: sha(s), size: s.length }, files };
if (!update.valid(feed)) throw Error('latest.json is not valid: ' + Object.keys(files).filter(p => !update.valid({ ...feed, files: { 'app/main.cjs': files['app/main.cjs'], 'package.json': files['package.json'], [p]: files[p] } })));
fs.writeFileSync(path.join(DIST, 'latest.json'), JSON.stringify(feed));
console.log(`${V}: ${Object.keys(files).length} files, ${fresh} new (${(bytes / 1e6).toFixed(1)} MB). Setup ${(s.length / 1e6).toFixed(0)} MB, light ${(fs.statSync(path.join(DIST, 'VailerFootball-Light.zip')).size / 1e6).toFixed(0)} MB`);
