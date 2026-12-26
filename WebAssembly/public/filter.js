// Separate sources and destinations make it possible to time repeated passes.
export async function loadFilter() {
  const response = await fetch("gray.wasm");
  if (!response.ok) throw Error("Could not load gray.wasm");
  return (await WebAssembly.instantiate(await response.arrayBuffer())).instance.exports;
}

export function jsGray(input, out) {
  for (let i = 0; i < input.length; ++i) {
    const p = input[i];
    const y = (77 * (p & 255) + 150 * ((p >>> 8) & 255) + 29 * ((p >>> 16) & 255)) >>> 8;
    out[i] = (p & 0xff000000) | (y * 0x010101);
  }
}

export function prepare(wasm, input) {
  const count = input.length;
  const src = 65536;
  const dst = src + input.byteLength;
  const extra = dst + input.byteLength - wasm.memory.buffer.byteLength;
  if (extra > 0) wasm.memory.grow(Math.ceil(extra / 65536));
  // Recreate views after grow, since the old buffer may have detached.
  const inside = new Uint32Array(wasm.memory.buffer, src, count);
  const outside = new Uint32Array(wasm.memory.buffer, dst, count);
  const js = new Uint32Array(count);
  const copy = new Uint32Array(count);
  inside.set(input);
  return {
    js, outside, copy,
    methods: {
      js: () => jsGray(input, js),
      scalar: () => wasm.scalar(src, dst, count),
      simd: () => wasm.gray4(src, dst, count),
      roundtrip: () => {
        inside.set(input);
        wasm.gray4(src, dst, count);
        copy.set(outside);
      }
    }
  };
}
