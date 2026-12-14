'use strict';
// 透明底和深色底共用原尺寸底稿，放大只复制整数像素。可传入单独输出目录。
const fs = require('node:fs'),
  path = require('node:path'),
  zlib = require('node:zlib'),
  assert = require('node:assert/strict');
const { count, delayMs } = require('./timing.cjs');
const { W, H, idx, pal, titles, records, frames } = require('./pose.cjs');
require('./check.cjs');
const outDir = process.argv[2] ? path.resolve(process.argv[2]) : path.resolve(__dirname, '..');
const name = '芙宁娜_双人侧身',
  seqDir = path.join(outDir, '逐帧'),
  cols = 6,
  aw = W * cols,
  ah = H * (count / cols);
assert.equal(count % cols, 0);
assert.equal(delayMs % 10, 0);
function u32(k) {
  let b = Buffer.alloc(4);
  b.writeUInt32BE(k >>> 0);
  return b;
}
function chunk(name, bytes) {
  const p = Buffer.concat([Buffer.from(name), bytes]);
  return Buffer.concat([u32(bytes.length), p, u32(zlib.crc32(p))]);
}
const rgb = pal.map((s) => Buffer.from(s, 'hex'));
function tile(frames, w, h, columns) {
  let a = new Uint8Array(w * columns * h * Math.ceil(frames.length / columns));
  frames.forEach((p, j) => {
    for (let y = 0; y < h; y++)
      a.set(p.subarray(y * w, y * w + w), (Math.floor(j / columns) * h + y) * w * columns + (j % columns) * w);
  });
  return a;
}
const U16 = (n) => Buffer.from([n % 256, (n >> 8) & 255]);
function encodeLzw(pixels) {
  const out = [],
    first = 64,
    end = 65,
    lut = new Map();
  let upcoming = 66,
    bits = 7,
    part = 0,
    filled = 0;
  function code(n) {
    part |= n << filled;
    filled += bits;
    while (filled >= 8) {
      out.push(part & 255);
      part >>>= 8;
      filled -= 8;
    }
  }
  code(first);
  let last = pixels[0];
  for (let i = 1; i < pixels.length; i++) {
    const px = pixels[i],
      k = last * 64 + px,
      e = lut.get(k);
    if (e !== undefined) {
      last = e;
      continue;
    }
    code(last);
    if (upcoming >= 1 << bits && bits < 12) bits++;
    if (upcoming < 4096) {
      lut.set(k, upcoming++);
    } else {
      code(first);
      upcoming = 66;
      bits = 7;
      lut.clear();
    }
    last = px;
  }
  code(last);
  if (upcoming >= 1 << bits && bits < 12) bits++;
  code(end);
  if (filled) out.push(part & 255);
  const blocks = [Buffer.from([6])];
  for (let i = 0; i < out.length; i += 255) {
    let sub = out.slice(i, i + 255);
    blocks.push(Buffer.from([sub.length, ...sub]));
  }
  blocks.push(Buffer.from([0]));
  return Buffer.concat(blocks);
}
function saveGif(file, k, seq, speed, clear) {
  const w = k * W,
    h = k * H;
  const table = Buffer.alloc(64 * 3);
  Buffer.concat(rgb).copy(table);
  const blocks = [
    Buffer.from('GIF89a'),
    U16(w),
    U16(h),
    Buffer.from([0xf5, 0, 0]),
    table,
    Buffer.from('21ff0b4e45545343415045322e300301000000', 'hex'),
  ];
  for (let f = 0; f < seq.length; f++) {
    const im = clear ? seq[f] : bg(seq[f]),
      m = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < W; x++) {
        let off = y * w + x * k;
        m.fill(im[Math.floor(y / k) * W + x], off, off + k);
      }
    }
    blocks.push(
      Buffer.from([0x21, 0xf9, 4, clear ? 9 : 4]),
      U16(speed),
      Buffer.from([0, 0, 0x2c, 0, 0, 0, 0]),
      U16(w),
      U16(h),
      Buffer.from([0]),
      encodeLzw(m)
    );
  }
  blocks.push(Buffer.from([0x3b]));
  put(file, Buffer.concat(blocks));
}

const bytes = pal.map((_, i) => [...rgb[i], i ? 255 : 0]);
function png(im, w, h) {
  const n = w * 4 + 1,
    raw = Buffer.alloc(h * n);
  assert.equal(im.length, w * h);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const rgba = bytes[im[y * w + x]];
      const p = y * n + 1 + x * 4;
      for (let v = 0; v < 4; v++) raw[p + v] = rgba[v];
    }
  return Buffer.concat([
    Buffer.from('89504e470d0a1a0a', 'hex'),
    chunk('IHDR', Buffer.concat([u32(w), u32(h), Buffer.from([8, 6, 0, 0, 0])])),
    chunk('IDAT', zlib.deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}
function bg(frame) {
  const im = frame.slice();
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const k = y * W + x;
      if (!im[k]) im[k] = y === 55 && x > 3 && x < 43 ? idx['2'] : idx['1'];
    }
  return im;
}
function mkdir(dir) {
  fs.mkdirSync(dir, { recursive: true });
}
function put(file, data) {
  fs.writeFileSync(path.join(outDir, file), data);
}
function zip(items) {
  const le = (n) => {
    const b = Buffer.alloc(4);
    b.writeUInt32LE(n >>> 0);
    return b;
  };

  const body = [],
    index = [];
  let p = 0;
  for (const [filename, data] of items) {
    const key = Buffer.from(filename);
    let metadata = [
      U16(20),
      U16(0x0800),
      U16(0),
      U16(0),
      U16(0x5d8e),
      le(zlib.crc32(data)),
      le(data.length),
      le(data.length),
      U16(key.length),
      U16(0),
    ];
    const entry = Buffer.concat([le(0x04034b50), ...metadata, key, data]);
    body.push(entry);
    index.push(Buffer.concat([le(0x02014b50), U16(20), ...metadata, U16(0), U16(0), U16(0), le(0), le(p), key]));
    p += entry.length;
  }
  const dir = Buffer.concat(index);
  return Buffer.concat([
    ...body,
    dir,
    le(0x06054b50),
    U16(0),
    U16(0),
    U16(items.length),
    U16(items.length),
    le(dir.length),
    le(p),
    U16(0),
  ]);
}
function label(i) {
  return i.toString().padStart(2, '0');
}
function toOra(atlas) {
  const items = [['mimetype', Buffer.from('image/openraster')]],
    layers = [];
  for (let i = 1; i <= titles.length; i++) {
    const plane = tile(
        records.map((r) => r.L[i]),
        W,
        H,
        cols
      ),
      src = 'data/layer' + label(i) + '.png';
    items.push([src, png(plane, aw, ah)]);
    const title = titles[i - 1].replaceAll('&', '&amp;').replaceAll('"', '&quot;').replaceAll('<', '&lt;');
    layers.unshift(
      '<layer name="' +
        title +
        '" src="' +
        src +
        '" opacity="1.0" x="0" y="0" visibility="visible" composite-op="svg:src-over" />'
    );
  }
  const stack =
    '<?xml version="1.0" encoding="UTF-8"?><image w="' +
    aw +
    '" h="' +
    ah +
    '" version="0.0.3" name="芙宁娜 · 双人侧身"><stack>' +
    layers.join('') +
    '</stack></image>';
  items.push(
    ['stack.xml', Buffer.from(stack)],
    ['mergedimage.png', atlas],
    ['Thumbnails/thumbnail.png', png(frames[0], W, H)]
  );
  return zip(items);
}

mkdir(outDir);
mkdir(seqDir);
const atlas = png(tile(frames, W, H, cols), aw, ah);
put(name + '_24帧.png', atlas);
put(name + '_24帧.ora', toOra(atlas));
for (let i = 0; i < count; i++) put('逐帧/' + label(i) + '.png', png(frames[i], W, H));
saveGif(name + '_10倍预览.gif', 10, frames, delayMs / 10, false);
saveGif(name + '_透明.gif', 1, frames, delayMs / 10, true);
console.log(
  '导出完成，' + W + ' × ' + H + '，' + count + ' 帧，' + count * delayMs + ' ms，' + titles.length + ' 层。'
);
