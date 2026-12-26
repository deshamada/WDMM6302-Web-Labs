// Each little-endian word is an RGBA pixel. Keep its high (alpha) byte.
function grayPixel(pixel: u32): u32 {
  const r = pixel & 255;
  const g = (pixel >> 8) & 255;
  const b = (pixel >> 16) & 255;
  const y = (77 * r + 150 * g + 29 * b) >> 8;
  return (pixel & 0xff000000) | (y * 0x010101);
}

export function scalar(src: usize, dst: usize, count: i32): void {
  for (let i = 0; i < count; ++i) {
    store<u32>(dst + i * 4, grayPixel(load<u32>(src + i * 4)));
  }
}

export function gray4(src: usize, dst: usize, count: i32): void {
  const mask = i32x4.splat(255);
  const alpha = i32x4.splat(0xff000000);
  let i: i32 = 0;
  for (; i + 4 <= count; i += 4) {
    const p = v128.load(src + i * 4);
    const r = v128.and(p, mask);
    const g = v128.and(i32x4.shr_u(p, 8), mask);
    const b = v128.and(i32x4.shr_u(p, 16), mask);
    const rg = i32x4.add(i32x4.mul(r, i32x4.splat(77)), i32x4.mul(g, i32x4.splat(150)));
    const y = i32x4.shr_u(i32x4.add(rg, i32x4.mul(b, i32x4.splat(29))), 8);
    const rgb = i32x4.mul(y, i32x4.splat(0x010101));
    v128.store(dst + i * 4, v128.or(rgb, v128.and(p, alpha)));
  }
  // Images with an odd width may have up to three pixels left over.
  scalar(src + i * 4, dst + i * 4, count - i);
}
