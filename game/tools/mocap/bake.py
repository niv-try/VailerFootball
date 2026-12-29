# Turns the soccer motion clips into the game's 15 bones. Usage: bake.py <clips dir> <out.json>
import sys, json, base64, numpy as np
SRC, OUT = sys.argv[1:3]
BONES = ['pelvis', 'spine_05', 'head', 'upperarm_r', 'lowerarm_r', 'hand_r', 'upperarm_l', 'lowerarm_l', 'hand_l',
         'thigh_r', 'calf_r', 'foot_r', 'thigh_l', 'calf_l', 'foot_l']
PAR = [-1, 0, 1, 1, 3, 4, 1, 6, 7, 0, 9, 10, 0, 12, 13]
CHILD = {3: 'lowerarm_r', 4: 'hand_r', 6: 'lowerarm_l', 7: 'hand_l', 9: 'calf_r', 10: 'foot_r', 12: 'calf_l', 13: 'foot_l'}
# clip, first, contact, last (frames), foot that kicks
CUTS = {'pass': ('08_Side_Foot_Kick', 26, 41, 64, 'R'), 'shot': ('09_Power_Kick', 62, 77, 104, 'L'),
        'shot2': ('10_Penalty_Kick_01', 182, 197, 224, 'R'), 'shot3': ('11_Penalty_Kick_02', 132, 147, 174, 'R'),
        'throw': ('07_Throw_In', 180, 197, 226, ''), 'joy1': ('12_Goal_Celebration_01', 1, 1, 105, ''),
        'joy2': ('13_Goal_Celebration_02', 1, 1, 106, ''), 'joy3': ('14_Goal_Celebration_03', 1, 1, 96, '')}


def mul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz], -1)


inv = lambda q: q * np.array([-1, -1, -1, 1.])
norm = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
game_q = lambda q: q[..., [0, 2, 1, 3]] * np.array([-1, -1, -1, 1.])   # Unreal (x, y, z) is game (x, z, y), and the hand changes
game_p = lambda p: p[..., [0, 2, 1]] / 100


def swing(a, b):   # shortest turn from a to b
    a, b = norm(np.array(a, float)), norm(np.array(b, float))
    return norm(np.append(np.cross(a, b), 1 + a @ b))


def mirror(Q, H):   # left and right change places
    o = [0, 1, 2, 6, 7, 8, 3, 4, 5, 12, 13, 14, 9, 10, 11]
    return Q[:, o] * np.array([1, -1, -1, 1.]), H * np.array([-1, 1, 1.])


out = {}
for key, (name, a, c, b, foot) in CUTS.items():
    d = json.load(open(f'{SRC}/{name}.json'))
    ref = {x['name']: x for x in d['bones']}
    P = d['poses'][a:b + 1]
    pos = lambda n: game_p(np.array([p[n][:3] for p in P]))
    rp = lambda n: game_p(np.array(ref[n]['pos'], float))
    G = []
    for i, n in enumerate(BONES):
        D = mul(game_q(np.array([p[n][3:] for p in P], float)), inv(game_q(np.array(ref[n]['rot'], float)))[None])
        if i == 1:   # the game has one chest bone: between the middle of the back and the shoulders
            E = mul(game_q(np.array([p['spine_03'][3:] for p in P], float)), inv(game_q(np.array(ref['spine_03']['rot'], float)))[None])
            E *= np.sign((D * E).sum(-1, keepdims=True)); D = norm(.6 * D + .4 * E)
        s = {5: 4, 8: 7}.get(i, i)
        if s in CHILD and i < 9:   # arms hang straight down in the game's rest pose
            D = mul(D, swing([0, -1, 0], rp(CHILD[s]) - rp(BONES[s]))[None])
        elif s in CHILD:
            D = mul(D, swing([0, -1, 0], rp(CHILD[s]) - rp(BONES[s]))[None])
        G.append(norm(D))
    k = c - a
    # facing: the kicking foot at contact, otherwise the body's average heading
    if foot:
        f = pos('foot_' + foot.lower()); v = f[k + 1] - f[k - 2]
    else:
        q = G[0]; v = np.array([(2 * (q[:, 0] * q[:, 2] + q[:, 3] * q[:, 1])).mean(), 0, (1 - 2 * (q[:, 0]**2 + q[:, 1]**2)).mean()])
    y = -np.arctan2(v[0], v[2]); Y = np.array([0, np.sin(y / 2), 0, np.cos(y / 2)])
    G = np.stack([mul(Y[None], g) for g in G], 1)
    H = pos('pelvis'); x, z = H[:, 0].copy(), H[:, 2].copy()
    H[:, 0], H[:, 2] = np.cos(y) * x + np.sin(y) * z, -np.sin(y) * x + np.cos(y) * z
    # the game moves the player over the pitch: keep only the sway around a smooth path
    t = np.linspace(-1, 1, len(H))
    for j in (0, 2): H[:, j] -= np.polyval(np.polyfit(t, H[:, j], 3), t)
    H[:, 1] /= rp('pelvis')[1]
    if foot == 'L': G, H = mirror(G, H)
    L = np.stack([G[:, i] if PAR[i] < 0 else mul(inv(G[:, PAR[i]]), G[:, i]) for i in range(15)], 1)
    for f in range(1, len(L)): L[f] *= np.where((L[f] * L[f - 1]).sum(-1, keepdims=True) < 0, -1, 1)
    e = lambda x: base64.b64encode(np.round(np.clip(x, -1.99, 1.99) * 16000).astype('<i2').tobytes()).decode()
    out[key] = {'n': len(L), 'c': k, 'q': e(L), 'h': e(H)}
    print(key, len(L), 'contact', k, 'yaw', round(np.degrees(y)), 'hip', H[:, 1].min().round(2), H[:, 1].max().round(2))
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
