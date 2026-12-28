# בונה את קולות הקהל מהקלטות אמיתיות ברישיון CC0 (OpenGameArt, Wyzowl SFX Kit). בלי מילים, בלי שירים
import subprocess, os, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100
D = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(D, '../../public/snd')
R = np.random.default_rng(7)

def load(f):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{D}/src/{f}', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(r, 'f4').astype('f8')
    return x / np.sqrt((x ** 2).mean())

def band(x, lo=None, hi=None, n=2):
    if lo: x = sosfilt(butter(n, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(n, hi, 'lp', fs=SR, output='sos'), x, axis=0)
    return x

def pick(x, sec, rate):
    """קטע אקראי מההקלטה, בקצב rate (מספר או עקומה), עם כניסה ויציאה רכות"""
    n = int(sec * SR)
    k = np.broadcast_to(np.asarray(rate, 'f8'), n) if np.ndim(rate) == 0 else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rate)), rate)
    p = np.cumsum(k)
    a, b = .4 * SR, len(x) - 1.2 * SR
    p += a + R.random() * max(0, b - a - p[-1])
    return np.interp(np.minimum(p, len(x) - 1), np.arange(len(x)), x)

def bed(x, sec, layers, rates, lo, hi):
    """מצע קהל בלי תפר: שכבות של קטעים קצרים שמתחלפים, על מעגל"""
    n = int(sec * SR); o = np.zeros((n, 2))
    for _ in range(layers):
        t = R.random() * sec; e = t + sec
        while t < e:
            d = R.uniform(4, 7); s = pick(x, d, R.uniform(*rates)); m = len(s)
            w = np.sin(np.pi * np.arange(m) / m) ; pan = R.uniform(.12, .88)
            i = (int(t * SR) + np.arange(m)) % n
            s = s * w * R.uniform(.6, 1.1)
            o[i, 0] += s * np.cos(pan * np.pi / 2); o[i, 1] += s * np.sin(pan * np.pi / 2)
            t += d / 2
    return cyc(lambda y: band(y, lo, hi), o)

def cyc(f, o):
    n = len(o); return f(np.concatenate([o, o]))[n:]

def room(x, sec=1.5, wet=.3):
    n = int(sec * SR); ir = R.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 5 / sec)[:, None]
    ir = band(ir, 180, 3200); ir /= np.sqrt((ir ** 2).sum(0))
    y = np.stack([fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)], 1)
    z = np.concatenate([x, np.zeros((n - 1, 2))]); return z * (1 - wet) + y * wet

def save(name, o, db, loop=False):
    if loop: o = np.concatenate([o, o[:SR // 2]])   # עודף, כדי שהלולאה תיסגר גם אחרי הדחיסה
    o = o * 10 ** (db / 20) / np.sqrt((o ** 2).mean()); o = np.tanh(o * .9) / .9
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-b:a', '128k', f'{OUT}/{name}.mp3'], input=o.astype('f4').tobytes(), check=True)
    print(name, round(len(o) / SR, 1), 's peak', round(float(np.abs(o).max()), 2))

def env(n, pts):
    t = np.arange(n) / SR; return np.interp(t, [p[0] for p in pts], [p[1] for p in pts])[:, None]

def main():
    crowd, app, big = load('crowd-1.mp3'), load('applause-1.mp3'), load('celebration-applause-big.flac')
    os.makedirs(OUT, exist_ok=True)
    # המיה רגועה: רחוקה ונמוכה, עם קצת מחיאות כפיים רחוקות
    def far(o, w=.35):
        n = len(o); return room(np.concatenate([o, o]), 1.8, w)[n:2 * n]
    a = bed(crowd, 40, 7, (.68, .92), 110, 1900); a /= a.std(); c = bed(app, 40, 2, (.8, 1), 400, 3500); c /= c.std()
    save('calm', far(a + c * .16), -21, True)
    # קהל דרוך: אותם אנשים, קרוב וחזק יותר
    a = bed(crowd, 30, 6, (.86, 1.08), 150, 5200); save('hot', far(a, .22), -18, True)
    # האוהדים שלך ליד הספסל: בית וחוץ מקבלים מצע אחר
    for k, r in (('home', (.84, .98)), ('away', (.96, 1.12))):
        save(k, far(bed(crowd, 24, 3, r, 180, 4600), .2), -19, True)
    # גול: פרץ, שיא ודעיכה למחיאות כפיים
    for i in (1, 2):
        n = int(11 * SR); o = np.zeros((n, 2))
        for j in range(9):
            s = pick(crowd, 11, R.uniform(.88, 1.16) * np.array([.93, 1.04, 1.03, 1, .98, .97, .96])); p = R.uniform(.1, .9)
            s = s * np.interp(np.arange(n) / SR, [0, R.uniform(.12, .45), 3, 6.5, 11], [0, 1.25, 1, .55, 0]); o += np.stack([s * np.cos(p * np.pi / 2), s * np.sin(p * np.pi / 2)], 1)
        cl = np.stack([pick(app, 11, 1.05), pick(app, 11, .95)], 1) * env(n, [(0, 0), (2, .3), (5, 1), (8, .8), (11, 0)])
        save(f'goal{i}', room(band(o / o.std(), 130, 7000) + cl * .45, 1.8, .25), -14)
    # "אוהו" על החמצה: אותו קהל, הגובה עולה מהר ויורד
    for i in (1, 2, 3):
        d = 2.5; n = int(d * SR); o = np.zeros((n, 2)); u = R.uniform(.95, 1.05)
        for j in range(10):
            s = pick(crowd, d, u * R.uniform(.9, 1.1) * np.array([.92, 1.12, 1.08, .98, .88, .8, .76])); p = R.uniform(.1, .9)
            s = s * np.interp(np.arange(n) / SR, [0, R.uniform(.1, .28), .75, 1.5, d], [0, 1, .85, .3, 0]); o += np.stack([s * np.cos(p * np.pi / 2), s * np.sin(p * np.pi / 2)], 1)
        o = band(o, 180, 2600); o /= o.std(); f = band(o, 380, 950); save(f'ooh{i}', room(o * .6 + f / f.std() * .7, 1.6, .3), -16)
    # מחיאות כפיים אמיתיות
    n = int(7 * SR); cl = np.stack([pick(app, 7, 1), pick(app, 7, .92)], 1); save('clap', room(cl * env(n, [(0, 0), (.6, 1), (4, .9), (7, 0)]), 1.4, .25), -19)

if __name__ == '__main__': main()
