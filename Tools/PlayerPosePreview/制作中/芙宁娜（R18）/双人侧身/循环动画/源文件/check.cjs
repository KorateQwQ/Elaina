'use strict';
const assert = require('node:assert/strict');
const { W, H, N, idx, pal, S, titles, over, limits, rowsOf, draw, records, frames } = require('./pose.cjs');
const { hit, count } = require('./timing.cjs');
// 人物分层按八邻域查断点，透底按四邻域查单像素孔。液滴有意分离，不参与人物连通检查。
function groups(arr, holes = false, eight = true, w = W) {
  const seen = new Set(),
    out = [];
  for (let k = 0; k < arr.length; k++) {
    if (seen.has(k) || Boolean(arr[k]) === holes) continue;
    let stk = [k],
      list = [],
      edge = false;
    seen.add(k);
    while (stk.length) {
      let v = stk.pop(),
        x = v % w,
        y = Math.floor(v / w);
      list.push(v);
      if (!x || x === w - 1 || !y || y === H - 1) edge = true;
      for (let i = -1; i <= 1; i++)
        for (let j = -1; j <= 1; j++) {
          if ((!eight && i * j !== 0) || x + i < 0 || x + i >= w || y + j < 0 || y + j >= H) continue;
          let m = v + i + j * w;
          if (seen.has(m) || Boolean(arr[m]) === holes) continue;
          seen.add(m);
          stk.push(m);
        }
    }
    if (!holes || !edge) out.push(list);
  }
  return out.sort((a, b) => b.length - a.length);
}

const overlap = (a, b) => a.filter((v, k) => v && b[k]).length;
const diff = (a, b) => a.reduce((sum, p, k) => sum + (p !== b[k]), 0);
const tone = pal.map((c) => {
  const [r, g, b] = Buffer.from(c, 'hex');
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
});

const gaps = [],
  changes = [],
  visible = [],
  amounts = [];
for (const { a, L, im, base } of records) {
  const label = '帧 ' + a.i,
    b = limits(im);
  assert.equal(L.length, titles.length + 1);
  assert(b.x0 >= 1 && b.x1 <= W - 2 && b.y0 >= 1 && b.y1 === H - 1, label + ' 画布边界');
  for (const part of [base, over(L.slice(1, 8)), over(L.slice(8, 19))])
    assert.equal(groups(part).length, 1, label + ' 人物断开');
  assert(!groups(base, true, false).some((g) => g.length === 1), label + ' 单像素透底');
  for (let j = 1; j <= 20; j++) assert.equal(groups(L[j]).length, 1, label + ' 断层 ' + j);
  for (const j of [2, 7, 11, 13]) assert.deepEqual(L[j].slice(W * 52), S[j].slice(W * 52), label + ' 脚踝 ' + j);
  assert.deepEqual(im.slice(W * 54), frames[0].slice(W * 54), label + ' 足底');
  for (let y = 52; y <= 53; y++)
    for (let x = 0; x < 42; x++) assert.equal(base[y * W + x], records[0].base[y * W + x], label + ' 脚踝外形');
  assert(overlap(L[20], L[14]) >= 20 && overlap(L[17], L[13]) >= 5, label + ' 手掌支点');
  assert(overlap(L[17], L[12]) >= 20 && overlap(L[12], L[16]) >= 10, label + ' 肩颈');
  assert(overlap(L[6], L[7]) > 0 && overlap(L[6], L[14]) > 0, label + ' 接触');
  assert(
    L[19].some((v, k) => v && !L[20][k]),
    label + ' 接触遮挡'
  );
  const pupils = base.filter((p) => [idx.o, idx.O, idx.q, idx.Q, idx.V].includes(p));
  if (a.eyelid === 0) {
    assert.equal(pupils.length, 7, label + ' 虹膜');
    assert(pupils.includes(idx.V) && pupils.includes(idx.Q) && pupils.includes(idx.o), label + ' 眼神');
  }
  if (a.eyelid === 2) assert.equal(pupils.length, 0, label + ' 闭眼');
  // 核对实际绘出的边缘和高光。压实时横向变窄，沿大腿弧线补回体积。
  const edge = rowsOf(L[14])[36 + a.fy].x0 - a.fx;
  assert.equal(edge, rowsOf(S[14])[36].x0 + a.press, label + ' 轮廓');
  assert(Math.abs(limits(L[14]).amount - limits(S[14]).amount) <= 2, label + ' 髋部面积');
  assert.equal(base[L[14].indexOf(idx.H)], idx.H, label + ' 高光遮挡');
  gaps.push(a.mx - a.fx);
  changes.push(diff(base, records[(a.i + count - 1) % count].base));
  visible.push(
    L[6].filter((v, k) => [idx.Z, idx.X, idx.U, idx.T, idx.S].includes(v) && !L.slice(7, 21).some((b) => b[k]))
      .length
  );
  const spray = L[21];
  amounts.push(limits(spray).amount);
  for (let k = 0; k < N; k++)
    if (spray[k]) {
      assert(k < 53 * W, label + ' 液滴触底');
      assert(Math.abs(tone[spray[k]] - tone[base[k] || idx['1']]) >= 35, label + ' 液滴与底色太接近');
    }
}
// 主动作推进两格到达峰值，延续三格，回程中途不反向。检测实际像素遮挡，避免只改轨迹表。
const span = gaps[hit] - Math.min(...gaps);
assert(gaps[hit] - gaps[hit - 2] >= span * 0.85 && gaps[hit] - gaps[hit - 1] > span * 0.5);
assert(visible[hit - 2] >= 25 && visible[hit - 1] >= 12 && visible.slice(hit, hit + 3).every((n) => n === 0));
assert(gaps.slice(hit, hit + 3).every((n) => n === Math.max(...gaps)));
assert.deepEqual(
  records.slice(hit, hit + 9).map((r) => r.a.press),
  [2, 2, 2, 1, 1, -1, -1, -1, 0]
);
for (let i = hit + 1; i <= count + 1; i++) {
  assert(gaps[i % count] <= gaps[(i - 1) % count], '回收反向 ' + i);
  assert(visible[i % count] >= visible[(i - 1) % count], '遮挡反向 ' + i);
}
assert.equal(changes.indexOf(Math.max(...changes)), hit);
assert(changes[0] < changes[hit] * 0.5, '首尾跳动');
assert.equal(amounts.findIndex(Boolean), hit);
assert.equal(amounts.findLastIndex(Boolean), hit + 7);
assert.equal(amounts.indexOf(Math.max(...amounts)), hit + 2);
assert(groups(records[hit + 3].L[21]).length >= 4, '液滴未分离');
assert.deepEqual(draw(count).im, frames[0]);
assert.equal(new Set(frames.map((a) => Buffer.from(a).toString('base64'))).size, count);
console.log(
  '通过动作检查，落点帧号 ' +
    hit +
    '，两步相对位移 ' +
    (gaps[hit - 1] - gaps[hit - 2]) +
    ' / ' +
    (gaps[hit] - gaps[hit - 1]) +
    ' px，最大飞溅面积 ' +
    Math.max(...amounts) +
    ' px。'
);
