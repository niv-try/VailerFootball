// נקודת הכניסה של הגרסה הקלה אחרי ההתקנה. כל השאר מתעדכן לבד.
const path = require('path');
const { pathToFileURL } = require('url');
const pick = require('./pick.cjs');
const seed = path.join(__dirname, 'game');
global.vfPick = () => pick(seed);
import(pathToFileURL(path.join(global.vfPick(), 'app', 'light.mjs')).href).then(m => m.main());
