// נקודת הכניסה של התוכנה המותקנת. קטן בכוונה: כל השאר, כולל מנגנון העדכון, מתעדכן לבד.
const path = require('path');
process.env.VF_RUNTIME = String(require('./runtime.json').n);
require(path.join(require('./pick.cjs')(path.join(__dirname, 'game')), 'app', 'main.cjs'));
