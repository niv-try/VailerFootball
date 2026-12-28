// בוחר איזו גרסה להפעיל: החדשה מבין זו שהותקנה לזו שהתעדכנה. גרסה שלא עלתה פעמיים נפסלת, וחוזרים לקודמת.
const fs = require('fs');
const path = require('path');
const os = require('os');
const HOME = process.env.VF_HOME || path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), '.local', 'share'), 'VailerFootball');
const STATE = path.join(HOME, 'state.json');
const json = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return null; } };
const num = v => String(v).split('.').reduce((a, n) => a * 1000 + (+n || 0), 0);

module.exports = function pick(seed) {
  const s = json(STATE) || {};
  const seedV = json(path.join(seed, 'package.json')).version;
  const at = v => path.join(HOME, 'versions', String(v));
  const whole = v => v && json(path.join(at(v), 'files.json')) && json(path.join(at(v), 'package.json'))?.version === v;
  const save = o => { try { fs.mkdirSync(HOME, { recursive: true }); fs.writeFileSync(STATE + '.tmp', JSON.stringify(Object.assign(s, o))); fs.renameSync(STATE + '.tmp', STATE); } catch {} };
  if (whole(s.cur) && num(s.cur) > num(seedV)) {
    if ((s.tries || 0) < 2) { save({ tries: (s.tries || 0) + 1 }); return at(s.cur); }
    save({ bad: s.cur, cur: s.prev, prev: null, tries: 0 });
    if (whole(s.cur) && num(s.cur) > num(seedV)) return at(s.cur);
  }
  return seed;
};
