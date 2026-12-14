'use strict';
const fs = require('node:fs'),
  path = require('node:path'),
  zlib = require('node:zlib'),
  assert = require('node:assert/strict');
const { at, pose, hit, count } = require('./timing.cjs');
const project = path.resolve(__dirname, '../../..');
const W = 56,
  H = 56,
  N = W * H;
const colors =
  'P=ffebdf H=fff6ed u=f7cebf p=e9aa9e s=d78c82 t=b56969 r=d7707c f=fabbaf g=b7666a E=302940 V=fffdf6 Q=3044a5 q=6a84f1 O=187dbf o=51ceff W=f5f7fc w=dce7f4 h=bacce5 m=8ea7ca d=647fa8 k=4a5986 a=bdeffa c=7accf4 i=498fd9 j=3662b3 b=7e93c2 l=873f54 e=f19092 n=ab515d v=ffd3c1 z=d9988b A=f2cdbb B=e8bbac C=d59f93 D=be877e F=a36c69 G=825258 I=614453 J=30293a K=443848 L=534656 M=776373 N=a57e7f R=70414d S=8e4d59 T=b5666e U=d78583 X=f9af9e Y=fff3dd Z=e59d91 1=2b3752 2=202b40 3=1d263c 4=34405a 5=ffd3ca 6=984f64 7=a76673 8=e5959d 9=455d83 !=ffffff ~=e1eff8 -=6986ac';
const pal = ['000000'],
  idx = { '.': 0 },
  ids = new Map();
for (const token of colors.split(' ')) {
  const [s, v] = token.split('=');
  idx[s] = pal.length;
  ids.set(v, pal.length);
  pal.push(v);
}
assert(pal.length <= 64);
function readPng(file) {
  const data = fs.readFileSync(file),
    width = data.readUInt32BE(16),
    height = data.readUInt32BE(20);
  assert(data.readUInt8(24) === 8 && data.readUInt8(25) === 6 && data[28] === 0);
  const chunks = [];
  for (let i = 8; i < data.length; ) {
    let n = data.readUInt32BE(i);
    if (data.toString('ascii', i + 4, i + 8) === 'IDAT') chunks.push(data.subarray(i + 8, i + 8 + n));
    i += n + 12;
  }
  const packed = zlib.inflateSync(Buffer.concat(chunks)),
    stride = 4 * width,
    raw = Buffer.alloc(stride * height),
    pixels = new Uint8Array(width * height);
  assert.equal(packed.length, (stride + 1) * height, file);
  const paeth = (a, b, c) => {
    const d = a + b - c,
      da = Math.abs(d - a),
      db = Math.abs(d - b),
      dc = Math.abs(d - c);
    return da <= db && da <= dc ? a : db <= dc ? b : c;
  };
  let p = 0;
  for (let y = 0; y < height; y++) {
    const kind = packed[p++];
    assert(kind <= 4);
    for (let x = 0; x < stride; x++) {
      const i = y * stride + x,
        a = x >= 4 ? raw[i - 4] : 0,
        b = y ? raw[i - stride] : 0,
        c = y && x >= 4 ? raw[i - 4 - stride] : 0;
      raw[i] = (packed[p++] + [0, a, b, (a + b) >> 1, paeth(a, b, c)][kind]) & 255;
    }
  }
  for (let i = 0; i < raw.length; i += 4) {
    if (raw[i + 3] === 0) continue;
    assert.equal(raw[i + 3], 255);
    const v = raw.toString('hex', i, i + 3);
    assert(ids.has(v), 'color ' + v + ' ' + file);
    pixels[i / 4] = ids.get(v);
  }
  return { width, height, pixels };
}
function over(items, n = N) {
  const map = new Uint8Array(n);
  for (let im of items) {
    assert.equal(im.length, n);
    for (let k = 0; k < n; k++) if (im[k]) map[k] = im[k];
  }
  return map;
}
function source(folder, flat, amount) {
  const src = path.join(project, folder),
    base = readPng(path.join(src, flat + '.png'));
  const names = fs
    .readdirSync(path.join(src, '图层'))
    .filter((v) => v.endsWith('.png'))
    .sort();
  assert.equal(names.length, amount);
  const plates = names.map((name, i) => {
    assert.equal(Number(name.slice(0, 2)), i + 1, name);
    const layer = readPng(path.join(src, '图层', name));
    assert(layer.width === base.width && layer.height === base.height, name);
    return layer.pixels;
  });
  assert.deepEqual(over(plates, base.pixels.length), base.pixels, folder + ' 分层合成与原图不匹配');
  return { ...base, names, plates: [null, ...plates] };
}
const ref = source('立绘', '芙宁娜', 10),
  side = source('双人侧身', '芙宁娜_双人侧身', 20),
  S = side.plates;
assert.equal(ref.width, 40);
assert.equal(ref.height, H);
assert.equal(side.width, W);
assert.equal(side.height, H);
const none = () => new Uint8Array(N);
function limits(a, w = W) {
  let x0 = w,
    x1 = -1,
    y0 = H,
    y1 = -1,
    amount = 0;
  for (let i = 0; i < a.length; i++)
    if (a[i]) {
      let x = i % w,
        y = Math.floor(i / w);
      x0 = Math.min(x0, x);
      x1 = Math.max(x1, x);
      y0 = Math.min(y0, y);
      y1 = Math.max(y1, y);
      amount++;
    }
  return { x0, x1, y0, y1, amount };
}
function rowsOf(a, w = W) {
  return Array.from({ length: H }, (_, y) => {
    const row = a.subarray(w * y, w * (y + 1)),
      x0 = row.findIndex(Boolean),
      x1 = row.findLastIndex(Boolean);
    return { y, x0, x1, mid: (x0 + x1) / 2, len: x0 < 0 ? 0 : x1 - x0 + 1, data: row };
  });
}
const rows = S.map((a) => a && rowsOf(a));
function pixel(a, x, y, v) {
  assert(Number.isInteger(v) && v >= 0 && v < pal.length, '未知色号');
  if (v === 0) return;
  assert(x >= 0 && x < W && y >= 0 && y < H && Number.isInteger(x) && Number.isInteger(y), 'bounds ' + x + ' ' + y);
  a[y * W + x] = v;
}
function run(a, x, y, code) {
  for (const s of code) {
    pixel(a, x, y, idx[s]);
    x++;
  }
}
const clamp = (v, lo = 0, hi = 1) => Math.max(lo, Math.min(hi, v)),
  mix = (p, q, t) => p + (q - p) * t,
  round = Math.round;
function interp(points, x) {
  let i = 1;
  while (i < points.length - 1 && x > points[i][0]) i++;
  const [p, a] = points[i - 1],
    [q, b] = points[i];
  return mix(a, b, clamp((x - p) / (q - p)));
}
function translate(a, dx, dy, width = W) {
  const b = none();
  for (let i = 0; i < a.length; i++) if (a[i]) pixel(b, (i % width) + dx, Math.floor(i / width) + dy, a[i]);
  return b;
}

// 由肩、髋、膝和足底的落点决定每段体积。保留色带内侧和阴影的原始宽度。
function band(dst, r, x, y, width) {
  if (!r.len || width <= 0) return;
  for (let i = 0; i < width; i++) {
    let u = i < 2 ? i : i >= width - 2 ? r.len - (width - i) : Math.floor(((i + 0.5) * r.len) / width);
    pixel(dst, x + i, y, r.data[r.x0 + clamp(u, 0, r.len - 1)]);
  }
}
function segment(id, anchors, adjust) {
  const out = none(),
    knots = anchors.map(([srcY, dx, dy]) => [srcY + dy, srcY, dx]);
  const back = knots.map(([y, source]) => [y, source]),
    slip = knots.map(([y, src, x]) => [y, x]);
  for (let i = 1; i < knots.length; i++) assert(knots[i][0] > knots[i - 1][0], 'bad joint ' + id);
  for (let y = knots[0][0]; y <= knots.at(-1)[0]; y++) {
    const sy = interp(back, y),
      iy = round(sy),
      r = rows[id][iy];
    if (!r.len) continue;
    const ref = rows[id][Math.floor(sy)],
      alt = rows[id][Math.ceil(sy)];
    const [extra, w] = adjust ? adjust(sy, y) : [0, 0];
    const center = interp(slip, y) + mix(ref.mid, alt.mid, sy % 1) + extra,
      wide = Math.max(1, r.len + round(w));
    band(out, r, round(center - (wide - 1) / 2), y, wide);
  }
  return out;
}
// 接触侧沿 x 方向受压，体积让给大腿上缘及下缘。整行重画以免旧外沿透出。
// 横向坐标以侧身原稿为准，从 y=31 往下。轮廓仅向对侧多扩一格，脚与膝保持在腿层里。
// prettier-ignore
const shapes={
 2:[ [28,'uuPPu'], [27,'puPPPPu'], [27,'suPPPPPu'], [28,'pPPPPPu'],
     [28,'sPPPPPPu'], [28,'sHPPPPPu'], [28,'tuPPPPPu'], [28,'puPPPPPu'],
     [28,'puPPPPu'], [29,'puPPPu'], [29,'puPPu'], [30,'pu'] ],
 1:[ [28,'uPPu'], [27,'uPPPPPu'], [27,'uPPPPPPu'], [27,'uPPPPPPu'],
     [27,'pPPPPPPu'], [27,'pPHPPPPu'], [27,'suPPPPPu'], [27,'puPPPPPu'],
     [28,'puPPPPu'], [28,'puPPPu'], [29,'puPPu'] ],
};
function hipPose(a) {
  const { fx, fy, press } = a;
  if (press > 0) {
    const hip = none();
    shapes[press].forEach(([x, code], j) => run(hip, x + fx, 31 + fy + j, code));
    return hip;
  }
  const hip = translate(S[14], fx, fy);
  if (press < 0) {
    run(hip, 25 + fx, 35 + fy, 'uPPHPPPPPu');
    run(hip, 25 + fx, 36 + fy, 'uPPPPPPPPu');
    run(hip, 26 + fx, 37 + fy, 'uPPPPPPPu');
  }
  return hip;
}
// 液滴从落点帧开始运动，离开后沿用落点的固定坐标，避免跟着人物回收。
// ! 是高光，~ 是亮面，- 是背光。相邻几滴先连成尖梢，再分头沿短弧下落。
// prettier-ignore
const sprayKeys = [
 [[-1,0,'~!'], [-2,1,'~!-'], [-1,2,'-']],
 [[-2,-1,'~'], [-2,0,'-!~'], [-4,1,'~!~'], [-5,2,'!-..~!.~'], [-1,3,'-~']],
 [[-6,0,'!~'], [-7,1,'~-'], [-3,1,'~'], [0,1,'-~'], [-4,2,'-!'], [-2,3,'~!'], [-3,4,'~!-'], [-3,5,'-'], [2,3,'~!']],
 [[-8,0,'~!'], [-9,1,'-~'], [-5,2,'!'], [-1,2,'!~'], [4,4,'-!'], [-4,5,'~'], [-5,6,'~!'], [-5,7,'-~'], [0,6,'~']],
 [[-10,1,'!'], [-11,2,'~'], [-7,4,'~'], [-1,4,'~!'], [5,6,'-'], [5,7,'!'], [-6,8,'~'], [-6,9,'!-'], [0,9,'!']],
 [[-12,4,'~'], [-8,6,'!'], [-1,6,'~'], [-1,7,'!'], [6,9,'-'], [-7,11,'!'], [0,11,'~']],
 [[-13,7,'-'], [-2,9,'~'], [-2,10,'!']],
 [[-2,12,'~']],
];
function splash(t) {
  const drops = none();
  if (t >= 0 && t < sprayKeys.length) {
    const x0 = 26 + at('fx', hit) + 1,
      y0 = 38 + at('fy', hit) + 3;
    for (const [x, y, code] of sprayKeys[t]) run(drops, x0 + x, y0 + y, code);
  }
  return drops;
}
// 用上传稿的实际虹膜、发丝和弧形呆毛，按照侧视稿的角度分别放置。
const tcolor = (x, y) => ref.pixels[y * ref.width + x];
function face(a) {
  const skin = S[16].slice();
  for (let x = 0; x < 3; x++) skin[21 * W + 42 + x] = tcolor(x + 18, 19);
  skin[22 * W + 42] = tcolor(20, 20);
  skin[22 * W + 43] = tcolor(19, 20);
  skin[22 * W + 44] = tcolor(19, 21);
  skin[23 * W + 42] = tcolor(20, 21);
  skin[23 * W + 43] = tcolor(19, 21);
  for (let y = 0; y < 3; y++) skin[(22 + y) * W + 48] = tcolor(24, 19 + y);
  if (a.eyelid) {
    run(skin, 41, 21, 'pspps');
    run(skin, 41, 22, 'uEEEP');
    run(skin, 41, 23, 'foVPP');
    run(skin, 47, 22, 'usp');
    run(skin, 47, 23, 'pEp');
    run(skin, 47, 24, 'fqu');
    if (a.eyelid === 2) {
      run(skin, 41, 22, 'sPuPP');
      run(skin, 41, 23, 'fEEEp');
      run(skin, 47, 23, 'PuP');
      run(skin, 47, 24, 'fEp');
    }
  }
  if (a.t >= -1 && a.t <= 8) {
    run(skin, 41, 24, 'feffP');
    run(skin, 47, 24, a.eyelid === 2 ? 'fEp' : 'fqu');
  }
  return translate(skin, a.hx, a.hy);
}
function frontHair(a) {
  const src = S[18].slice();
  src.fill(0, 0, 12 * W);
  const twist = a.curl;
  if (!twist) {
    const tuft = ref.plates[10];
    for (let y = 4; y <= 9; y++) {
      for (let x = 14; x < 26; x++) if (tuft[y * 40 + x]) pixel(src, 65 - x, y + 2, tuft[y * 40 + x]);
    }
  } else {
    const widths =
      twist === -2
        ? [
            [-2, 1],
            [-3, 2],
            [-4, 3],
            [-4, 3],
            [-3, 2],
          ]
        : [
            [-1, 1],
            [-2, 2],
            [-3, 3],
            [-3, 3],
            [-2, 2],
          ];
    const axis = 46 + twist;
    for (let u = 0; u < 5; u++) {
      const [l, r] = widths[u];
      if (u === 0) {
        run(src, axis + l, 6, 'W'.repeat(r - l + 1));
        continue;
      }
      const x = axis + l,
        w = axis + r;
      pixel(src, x, 6 + u, idx[[null, 'W', 'w', 'c', 'i'][u]]);
      if (u === 4) pixel(src, x + 1, 6 + u, idx.c);
      pixel(src, w, 6 + u, idx[u < 3 ? 'W' : 'w']);
    }
    const link = axis + 2;
    run(src, Math.min(link, 46), 11, link > 46 ? 'hmw' : 'whm');
  }
  const strand = none();
  for (let i = 0; i < N; i++)
    if (src[i]) {
      const x = i % W,
        y = Math.floor(i / W),
        d = y > 25 ? round(((y - 25) * at('curl', a.i - 1)) / 6) : 0;
      pixel(strand, Math.min(54 - a.hx, x + d), y, src[i]);
    }
  return translate(strand, a.hx, a.hy);
}
function locks(id, a) {
  const close = id === 9,
    first = close ? 24 : 23,
    last = close ? 49 : 47;
  const tipX = close ? at('tail', a.i - 1) : round(at('tail', a.i - 2) * 0.72) - 1,
    tipY = at('hy', a.i - (close ? 3 : 2));
  const lag = at('hx', a.i - 2),
    dy = round(0.67 * at('hy', a.i - 1) + 0.33 * a.sy);
  const out = none();
  for (let y = first + a.hy; y <= last + tipY; y++) {
    const target = interp(
        [
          [first + a.hy, first],
          [33 + dy, 33],
          [last + tipY, last],
        ],
        y
      ),
      srcY = round(target),
      r = rows[id][srcY];
    const middle = close ? 36 : 35;
    const xShift = interp(
      [
        [first, a.hx],
        [29, mix(a.hx, lag, 0.54)],
        [middle, close ? clamp(lag * 0.54 + a.tail * 0.59, -2, 0.43) : lag * 0.58 + at('tail', a.i) * 0.5],
        [last - 4, tipX],
        [last, tipX],
      ],
      target
    );
    const amount = round(xShift);
    const start = Math.min(r.x0 + amount, W - r.len - 1);
    band(out, r, start, y, r.len);
  }
  return out;
}
function legs(plates, a) {
  const { mx, my, mk, mky, fx, fy, fk, fky } = a;
  for (let id of [2, 7, 11, 13]) {
    const man = id < 8,
      far = id === 2 || id === 11;
    const hipX = man ? mx : fx,
      hipY = man ? my : fy,
      kneeX = man ? (far ? round(0.85 * mk + 0.1 * mx) : mk) : fk,
      kneeY = man ? mky : fky;
    const thighY = man ? 38 : 37,
      top = limits(S[id]).y0;
    plates[id] = segment(
      id,
      [
        [top, hipX, hipY],
        [thighY, hipX, hipY],
        [45, kneeX, kneeY],
        [48, kneeX * 0.68, kneeY],
        [52, 0, 0],
        [55, 0, 0],
      ],
      (y) => [0, man && !far && a.mx >= 3 && y >= 40 && y < 43 ? 1 : 0]
    );
  }
}
function male(a, L) {
  const { mx, my, ms, mt, mxHead, myHead, palmX, palmY } = a;
  L[3] = segment(3, [
    [14, mxHead, myHead],
    [19, ms, mt],
    [24, ms, mt],
    [30, mix(ms, mx, 0.65), round((mt + my) / 2)],
    [35, mx, my],
    [42, mx, my],
  ]);
  L[4] = translate(S[4], mxHead, myHead);
  L[5] = segment(
    5,
    [
      [26, mix(ms, mx, 0.58), mt],
      [31, mix(mx, ms, 0.26), round((mt + my) / 2)],
      [36, mx, my],
    ],
    (y) => [0, a.press > 0 && y > 30 ? -1 : 0]
  );
  L[1] = segment(1, [
    [18, ms, mt],
    [24, mix(ms, palmX, 0.48), mt],
    [29, palmX, palmY],
    [32, palmX, palmY],
  ]);
  // 肘部在向前压低时略向下折，手掌随对方胯部走。
  const arm = none(),
    elbow = round(ms * 0.6 + palmX * 0.4),
    drop = round(mt * 0.52 + palmY * 0.48) + (a.t >= 0 && a.t <= 5 ? 1 : 0);
  for (let x = 6 + ms; x <= 36 + palmX; x++) {
    const coords = [
      [6 + ms, 6],
      [12 + ms, 12],
      [18 + elbow, 18],
      [28 + palmX, 28],
      [36 + palmX, 36],
    ];
    const u = round(interp(coords, x)),
      offset = round(
        interp(
          [
            [6, mt],
            [11, mt],
            [19, drop],
            [29, palmY],
            [36, palmY],
          ],
          u
        )
      );
    for (let y = 18; y <= 36; y++) if (S[20][y * W + u]) pixel(arm, x, y + offset, S[20][y * W + u]);
  }
  L[20] = arm;
}

function female(a, L) {
  const { fx, fy, fk, fky, sx, sy, hx, hy, i } = a;
  L[8] = locks(8, a);
  L[9] = locks(9, a);
  L[15] = translate(S[15], hx, hy);
  L[16] = face(a);
  L[18] = frontHair(a);
  const torso = none();
  // 以髋部和颈部为两端画腰线，胸部有独立的迟滞。
  const heave = clamp(at('hy', i - 2) - sy, -1, 1);
  for (let x = 28 + fx; x <= 46 + sx; x++) {
    const srcX = round(
      interp(
        [
          [28 + fx, 28],
          [33 + fx, 33],
          [41 + sx, 41],
          [46 + sx, 46],
        ],
        x
      )
    );
    for (let y = 22; y <= 38; y++) {
      let c = S[12][y * W + srcX];
      if (!c) continue;
      let delta = interp(
        [
          [28, fy],
          [32, fy],
          [38, mix(fy, sy, 0.63)],
          [42, sy],
          [46, sy],
        ],
        srcX
      );
      const under = clamp((y - 29) / 3) * clamp((srcX - 39) / 4);
      delta = mix(delta, hy, clamp((27 - y) / 4));
      delta += under * heave * 0.74;
      pixel(torso, x, y + round(delta), c);
    }
  }
  for (let x = 28; x <= 46 + sx; x++) {
    let first = -1,
      last = -1;
    for (let y = 18; y <= 43; y++)
      if (torso[y * W + x]) {
        if (first < 0) first = y;
        last = y;
      }
    for (let y = first + 1; y < last; y++) if (!torso[y * W + x]) torso[y * W + x] = torso[(y - 1) * W + x];
  }
  L[12] = torso;
  L[14] = hipPose(a);
  // 以双肩和膝盖为约束，按人体肘关节的弯曲方向确定上臂和前臂，再以整数像素绘制。
  const flex = clamp(round((sy - fky + 2) * 0.63), 0, 3);
  L[10] = segment(10, [
    [25, sx, sy],
    [28, sx, sy],
    [34, round((sx + fk) * 0.5) - Math.min(flex, 2), round((sy + fky) * 0.5)],
    [41, fk, fky],
    [43, fk, fky],
  ]);
  const rise = a.t >= -6 && a.t <= -1 ? -1 : a.t >= 2 && a.t <= 6 ? 1 : 0;
  const wristY = 42 + fky + rise,
    shoulderY = 27 + sy,
    wristX = 35 + fk,
    shoulderX = 43 + sx;
  const vx = wristX - shoulderX,
    vy = wristY - shoulderY,
    dist = Math.hypot(vx, vy);
  const bend = clamp(Math.sqrt(Math.max(0, 9.2 ** 2 - (dist * 0.5) ** 2)), 0.42, 4.82);
  const jx = (wristX + shoulderX) * 0.5 + (vy * bend) / dist,
    jy = (wristY + shoulderY) * 0.5 - (vx * bend) / dist;
  const centre = [
    [shoulderY - 2, shoulderX - 0.35],
    [shoulderY, shoulderX],
    [jy, jx],
    [wristY, wristX],
    [wristY + 2, wristX - 1],
  ];
  const armPlate = none();
  for (let y = shoulderY - 2; y <= wristY + 2; y++) {
    let x = interp(centre, y),
      along = interp(
        [
          [shoulderY - 2, 25],
          [shoulderY, 27],
          [jy, 35],
          [wristY, 42],
          [wristY + 2, 44],
        ],
        y
      ),
      r = rows[17][round(along)];
    if (y >= wristY) r = rows[17][42 + y - wristY];
    let wide = r.len;
    const slope = interp(centre, y + 0.5) - interp(centre, y - 0.5);
    if (y > jy + 0.5 && y < wristY) wide = Math.min(6, round(3.15 * Math.hypot(1, slope)));
    if (Math.abs(y - jy) < 1.2) wide = 4;
    band(armPlate, r, round(x - (wide - 1) / 2), y, wide);
  }
  L[17] = armPlate;
  const arm = L[17];
  run(arm, 43 + sx, 27 + sy, 'ust');
  // 眼睛和下巴始终留在扶膝的前臂上方。
  for (let k = 0; k < N; k++) if (L[16][k] && arm[k]) arm[k] = 0;
  for (let x = 42 + hx; x <= 46 + hx; x++) {
    const chin = 26 + hy;
    if (!L[16][chin * W + x]) continue;
    if (arm[(chin + 1) * W + x]) arm[(chin + 1) * W + x] = x >= 44 + hx ? idx.t : idx.s;
    else if (torso[(chin + 1) * W + x]) torso[(chin + 1) * W + x] = idx.t;
  }
}
function join(a, L) {
  // 根据两侧外轮廓计算可见长度。被身体遮住的部分始终在腿层下。
  const { mx, my, fx, fy } = a,
    body = none(),
    rim = none();
  const start = 20 + mx,
    y0 = 39 + my,
    stop = 26 + fx,
    y1 = 38 + fy;
  for (let y = -3; y <= 3; y++)
    for (let x = -1; x <= 2; x++) {
      const c = S[6][(39 + y) * W + 20 + x];
      if (c) pixel(body, start + x, y0 + y, c);
    }
  // 基部始终延至近腿之下。大幅屈膝时髋关节与腿的横向位移不同。
  const roots = rowsOf(L[7]);
  for (let y = y0 - 2; y <= y0 + 1; y++) {
    const legEdge = roots[y].x1;
    for (let x = legEdge - 1; x < start; x++) pixel(body, x, y, x < legEdge ? idx.C : y < y0 ? idx.F : idx.D);
  }
  run(body, start, y0 - 2, 'GF');
  run(body, start, y0 - 1, 'FG');
  run(body, start, y0, 'FG');
  run(body, start + 1, y0 + 1, 'FT');
  run(body, start + 1, y0 + 2, 'CDF');
  run(body, start + 2, y0 + 3, 'FD');
  for (let x = start + 2; x <= stop + 2; x++) {
    const v = clamp((x - start - 1) / Math.max(1, stop - start));
    const cy = round(mix(y0, y1, v));
    let grad = x === start + 2 ? 'STUS' : x >= stop - 1 ? 'TUUT' : 'UXZT';
    if (x === stop - 2 && a.t < -1) grad = 'UZZT';
    for (let t = 0; t < 4; t++) pixel(body, x, cy + t - 1, idx[grad[t]]);
  }
  if (a.press > 0) {
    // 阴影随受力边缘移动，在压实的几帧压住交界，卸力时减薄。
    const edge = stop + a.press;
    run(rim, edge - 1, y1 - 1, 'Gpu');
    run(rim, edge - 1, y1, 'Stp');
    run(rim, edge - 1, y1 + 1, 'Gpu');
  } else if (a.press < 0) {
    run(rim, stop, y1, 't');
    run(rim, stop + 1, y1 + 1, 'sp');
    run(rim, stop + 1, y1 + 2, 'p');
  } else {
    run(rim, stop, y1 - 1, 'p');
    run(rim, stop, y1, 'ns');
    run(rim, stop, y1 + 1, 'gs');
    run(rim, stop + 1, y1 + 2, 'sp');
  }
  L[6] = body;
  L[19] = rim;
}
// 交叠的发束、手指与腰背形成的单像素透底点，归到相邻的真实图层。
function joinEdges(L) {
  const im = over(L.slice(1));
  const dirs = [-1, 1, -W, W];
  for (let y = 24; y < 48; y++)
    for (let x = 15; x < 53; x++) {
      const k = y * W + x;
      if (im[k] || dirs.some((d) => !im[k + d])) continue;
      const neighbors = dirs.map((d) => L.findLastIndex((plate) => plate && plate[k + d]));
      let target = neighbors.find((j) => neighbors.filter((v) => v === j).length >= 2);
      if (!target) target = neighbors[3];
      const pick = dirs[neighbors.indexOf(target)];
      L[target][k] = L[target][k + pick];
    }
}
function draw(i) {
  const a = pose(i),
    L = Array(S.length);
  legs(L, a);
  male(a, L);
  female(a, L);
  join(a, L);
  joinEdges(L);
  const base = over(L.slice(1));
  L.push(splash(a.t));
  return { a, L, base, im: over([base, L.at(-1)]) };
}
const records = Array.from({ length: count }, (_, i) => draw(i)),
  frames = records.map((r) => r.im);

const titles = side.names.map((name) => path.parse(name).name).concat('21 飞溅 · 液滴');
module.exports = { W, H, N, idx, pal, S, titles, over, limits, rowsOf, draw, records, frames };
