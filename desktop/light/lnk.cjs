// כותב קובץ קיצור דרך של Windows (MS-SHLLINK), בלי להריץ סקריפטים
const str = s => { const b = Buffer.alloc(2 + s.length * 2); b.writeUInt16LE(s.length); b.write(s, 2, 'utf16le'); return b; };
exports.lnk = ({ target, args, cwd, icon, minimized }) => {
  const h = Buffer.alloc(76);
  h.writeUInt32LE(76, 0);
  Buffer.from('0114020000000000c000000000000046', 'hex').copy(h, 4);
  // LinkInfo, תיקייה, פרמטרים, סמל, Unicode, נתיב מלא בבלוק נפרד
  h.writeUInt32LE(0x2 | 0x10 | 0x20 | 0x40 | 0x80 | 0x200, 20);
  h.writeUInt32LE(0x80, 24);
  h.writeUInt32LE(minimized ? 7 : 1, 60);
  const ansi = Buffer.from(target.replace(/[^\x20-\x7e]/g, '?') + '\0', 'latin1');
  const wide = Buffer.from(target + '\0', 'utf16le');
  const vol = Buffer.alloc(17); vol.writeUInt32LE(17, 0); vol.writeUInt32LE(3, 4); vol.writeUInt32LE(16, 12);
  const head = 0x24, base = head + vol.length, suffix = base + ansi.length, wbase = suffix + 1, wsuffix = wbase + wide.length;
  const info = Buffer.alloc(wsuffix + 2);
  [info.length, head, 1, head, base, 0, suffix, wbase, wsuffix].forEach((v, i) => info.writeUInt32LE(v, i * 4));
  vol.copy(info, head); ansi.copy(info, base); wide.copy(info, wbase);
  const env = Buffer.alloc(0x314); // EnvironmentVariableDataBlock
  env.writeUInt32LE(0x314, 0); env.writeUInt32LE(0xa0000001, 4);
  ansi.copy(env, 8, 0, 259); wide.copy(env, 268, 0, 518);
  return Buffer.concat([h, info, str(cwd), str(args), str(icon), env, Buffer.alloc(4)]);
};
