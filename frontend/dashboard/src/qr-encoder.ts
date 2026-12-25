// SPDX-License-Identifier: MIT
/**
 * Minimal zero-dependency QR Code encoder (Byte mode, ECC Level M, Versions 1–10).
 * Produces crisp inline SVG data URLs offline inside Home Assistant Shadow DOM
 * without external API calls or global script dependencies.
 */

interface VersionSpec {
  size: number;
  totalData: number;
  ecPerBlock: number;
  blocks: number[];
  align: number[];
}

// ISO/IEC 18004 Table 9 for Error Correction Level M (Versions 1..10)
const VERSIONS_M: Record<number, VersionSpec> = {
  1: { size: 21, totalData: 16, ecPerBlock: 10, blocks: [16], align: [] },
  2: { size: 25, totalData: 28, ecPerBlock: 16, blocks: [28], align: [6, 18] },
  3: { size: 29, totalData: 44, ecPerBlock: 26, blocks: [44], align: [6, 22] },
  4: { size: 33, totalData: 64, ecPerBlock: 18, blocks: [32, 32], align: [6, 26] },
  5: { size: 37, totalData: 86, ecPerBlock: 24, blocks: [43, 43], align: [6, 30] },
  6: { size: 41, totalData: 108, ecPerBlock: 16, blocks: [27, 27, 27, 27], align: [6, 34] },
  7: { size: 45, totalData: 124, ecPerBlock: 18, blocks: [31, 31, 31, 31], align: [6, 22, 38] },
  8: { size: 49, totalData: 154, ecPerBlock: 22, blocks: [38, 38, 39, 39], align: [6, 24, 42] },
  9: { size: 53, totalData: 182, ecPerBlock: 22, blocks: [36, 36, 36, 37, 37], align: [6, 26, 46] },
  10: { size: 57, totalData: 216, ecPerBlock: 26, blocks: [43, 43, 43, 43, 44], align: [6, 28, 50] },
};

// Format info strings (ECC M = 00, mask 0..7) with BCH(15,5) + mask 0x5412
const FORMAT_INFO_M = [0x5412, 0x5125, 0x5e7c, 0x5b4b, 0x45f9, 0x40ce, 0x4f97, 0x4aa0];

// Version info strings (Versions 7..10) BCH(18,6)
const VERSION_INFO: Record<number, number> = {
  7: 0x07c94,
  8: 0x085bc,
  9: 0x09a99,
  10: 0x0a4d3,
};

const GF_EXP = new Uint8Array(512);
const GF_LOG = new Uint8Array(256);
(() => {
  let x = 1;
  for (let i = 0; i < 255; i++) {
    GF_EXP[i] = x;
    GF_LOG[x] = i;
    x <<= 1;
    if (x & 0x100) x ^= 0x11d;
  }
  for (let i = 255; i < 512; i++) GF_EXP[i] = GF_EXP[i - 255];
})();

function gfMul(a: number, b: number): number {
  return a === 0 || b === 0 ? 0 : GF_EXP[GF_LOG[a] + GF_LOG[b]];
}

function rsGeneratorPoly(degree: number): Uint8Array {
  let poly = new Uint8Array([1]);
  for (let i = 0; i < degree; i++) {
    const next = new Uint8Array(poly.length + 1);
    const root = GF_EXP[i];
    for (let j = 0; j < poly.length; j++) {
      next[j] ^= poly[j];
      next[j + 1] ^= gfMul(poly[j], root);
    }
    poly = next;
  }
  return poly;
}

function rsEncode(data: Uint8Array, ecCount: number): Uint8Array {
  const gen = rsGeneratorPoly(ecCount);
  const res = new Uint8Array(ecCount);
  for (const byte of data) {
    const factor = byte ^ res[0];
    res.copyWithin(0, 1);
    res[ecCount - 1] = 0;
    for (let j = 0; j < ecCount; j++) {
      res[j] ^= gfMul(gen[j + 1], factor);
    }
  }
  return res;
}

function selectVersion(byteLen: number): number {
  for (let v = 1; v <= 10; v++) {
    const headerBits = v >= 10 ? 20 : 12; // 4-bit mode + 8/16-bit length
    const capBytes = Math.floor((VERSIONS_M[v].totalData * 8 - headerBits) / 8);
    if (byteLen <= capBytes) return v;
  }
  return 0;
}

function buildCodewords(bytes: Uint8Array, version: number): Uint8Array {
  const spec = VERSIONS_M[version];
  const bits: number[] = [];
  const pushBits = (val: number, len: number) => {
    for (let i = len - 1; i >= 0; i--) bits.push((val >>> i) & 1);
  };
  pushBits(0b0100, 4); // Byte mode
  pushBits(bytes.length, version >= 10 ? 16 : 8);
  for (const b of bytes) pushBits(b, 8);
  const maxBits = spec.totalData * 8;
  for (let i = 0; i < 4 && bits.length < maxBits; i++) bits.push(0);
  while (bits.length % 8 !== 0) bits.push(0);
  const data = new Uint8Array(spec.totalData);
  const byteCount = bits.length / 8;
  for (let i = 0; i < byteCount; i++) {
    let v = 0;
    for (let j = 0; j < 8; j++) v = (v << 1) | bits[i * 8 + j];
    data[i] = v;
  }
  const padBytes = [0xec, 0x11];
  for (let i = byteCount, p = 0; i < spec.totalData; i++, p = (p + 1) & 1) {
    data[i] = padBytes[p];
  }

  const dataBlocks: Uint8Array[] = [];
  const ecBlocks: Uint8Array[] = [];
  let offset = 0;
  for (const len of spec.blocks) {
    const slice = data.subarray(offset, offset + len);
    dataBlocks.push(slice);
    ecBlocks.push(rsEncode(slice, spec.ecPerBlock));
    offset += len;
  }

  const out: number[] = [];
  const maxBlockLen = Math.max(...spec.blocks);
  for (let i = 0; i < maxBlockLen; i++) {
    for (const b of dataBlocks) if (i < b.length) out.push(b[i]);
  }
  for (let i = 0; i < spec.ecPerBlock; i++) {
    for (const b of ecBlocks) out.push(b[i]);
  }
  return new Uint8Array(out);
}

function createMatrix(version: number): { grid: Int8Array[]; reserved: boolean[][] } {
  const { size, align } = VERSIONS_M[version];
  const grid = Array.from({ length: size }, () => new Int8Array(size));
  const reserved = Array.from({ length: size }, () => new Array<boolean>(size).fill(false));

  const setModule = (r: number, c: number, dark: boolean) => {
    if (r < 0 || c < 0 || r >= size || c >= size) return;
    grid[r][c] = dark ? 1 : 0;
    reserved[r][c] = true;
  };

  const placeFinder = (row: number, col: number) => {
    for (let dr = -1; dr <= 7; dr++) {
      for (let dc = -1; dc <= 7; dc++) {
        const r = row + dr;
        const c = col + dc;
        if (r < 0 || c < 0 || r >= size || c >= size) continue;
        const dark =
          dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6 &&
          (dr === 0 || dr === 6 || dc === 0 || dc === 6 || (dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4));
        setModule(r, c, dark);
      }
    }
  };

  placeFinder(0, 0);
  placeFinder(0, size - 7);
  placeFinder(size - 7, 0);

  for (let i = 8; i < size - 8; i++) {
    setModule(6, i, i % 2 === 0);
    setModule(i, 6, i % 2 === 0);
  }

  for (const r of align) {
    for (const c of align) {
      if ((r <= 8 && c <= 8) || (r <= 8 && c >= size - 9) || (r >= size - 9 && c <= 8)) continue;
      for (let dr = -2; dr <= 2; dr++) {
        for (let dc = -2; dc <= 2; dc++) {
          const dark = Math.max(Math.abs(dr), Math.abs(dc)) !== 1;
          setModule(r + dr, c + dc, dark);
        }
      }
    }
  }

  // Dark module & reserve format info areas
  setModule(size - 8, 8, true);
  for (let i = 0; i <= 8; i++) {
    if (i !== 6) {
      reserved[8][i] = true;
      reserved[i][8] = true;
    }
  }
  for (let i = 0; i < 8; i++) reserved[8][size - 1 - i] = true;
  for (let i = 0; i < 7; i++) reserved[size - 1 - i][8] = true;

  if (version >= 7) {
    const bits = VERSION_INFO[version];
    for (let i = 0; i < 18; i++) {
      const dark = ((bits >>> i) & 1) === 1;
      const a = Math.floor(i / 3);
      const b = i % 3;
      setModule(a, size - 11 + b, dark);
      setModule(size - 11 + b, a, dark);
    }
  }
  return { grid, reserved };
}

function writeFormatInfo(grid: Int8Array[], mask: number): void {
  const size = grid.length;
  const fmt = FORMAT_INFO_M[mask];
  for (let i = 0; i <= 5; i++) grid[8][i] = (fmt >>> i) & 1;
  grid[8][7] = (fmt >>> 6) & 1;
  grid[8][8] = (fmt >>> 7) & 1;
  grid[7][8] = (fmt >>> 8) & 1;
  for (let i = 9; i < 15; i++) grid[14 - i][8] = (fmt >>> i) & 1;
  for (let i = 0; i < 7; i++) grid[size - 1 - i][8] = (fmt >>> i) & 1;
  for (let i = 7; i < 15; i++) grid[8][size - 15 + i] = (fmt >>> i) & 1;
}

function placeDataBits(grid: Int8Array[], reserved: boolean[][], codewords: Uint8Array): void {
  const size = grid.length;
  let bitIdx = 0;
  const totalBits = codewords.length * 8;
  let upward = true;
  for (let right = size - 1; right >= 1; right -= 2) {
    if (right === 6) right = 5;
    for (let vert = 0; vert < size; vert++) {
      const r = upward ? size - 1 - vert : vert;
      for (let j = 0; j < 2; j++) {
        const c = right - j;
        if (reserved[r][c]) continue;
        let dark = false;
        if (bitIdx < totalBits) {
          dark = ((codewords[bitIdx >>> 3] >>> (7 - (bitIdx & 7))) & 1) === 1;
          bitIdx++;
        }
        grid[r][c] = dark ? 1 : 0;
      }
    }
    upward = !upward;
  }
}

function maskBit(mask: number, r: number, c: number): boolean {
  switch (mask) {
    case 0: return (r + c) % 2 === 0;
    case 1: return r % 2 === 0;
    case 2: return c % 3 === 0;
    case 3: return (r + c) % 3 === 0;
    case 4: return (Math.floor(r / 2) + Math.floor(c / 3)) % 2 === 0;
    case 5: return ((r * c) % 2) + ((r * c) % 3) === 0;
    case 6: return (((r * c) % 2) + ((r * c) % 3)) % 2 === 0;
    default: return (((r + c) % 2) + ((r * c) % 3)) % 2 === 0;
  }
}

function penaltyScore(grid: Int8Array[]): number {
  const n = grid.length;
  let score = 0;
  for (let r = 0; r < n; r++) {
    let run = 1;
    for (let c = 1; c < n; c++) {
      if (grid[r][c] === grid[r][c - 1]) run++;
      else {
        if (run >= 5) score += 3 + (run - 5);
        run = 1;
      }
    }
    if (run >= 5) score += 3 + (run - 5);
  }
  for (let c = 0; c < n; c++) {
    let run = 1;
    for (let r = 1; r < n; r++) {
      if (grid[r][c] === grid[r - 1][c]) run++;
      else {
        if (run >= 5) score += 3 + (run - 5);
        run = 1;
      }
    }
    if (run >= 5) score += 3 + (run - 5);
  }
  return score;
}

/** Encodes a UTF-8 string into an inline SVG data URL QR code (ECC Level M, quiet zone = 2). */
export function encodeQrSvgDataUrl(text: string): string {
  const bytes = new TextEncoder().encode(text);
  const version = selectVersion(bytes.length);
  if (version === 0) return "";
  const codewords = buildCodewords(bytes, version);
  const { grid: base, reserved } = createMatrix(version);
  placeDataBits(base, reserved, codewords);

  const size = base.length;
  let bestMask = 0;
  let bestScore = Number.POSITIVE_INFINITY;
  let bestGrid = base;
  for (let mask = 0; mask < 8; mask++) {
    const candidate = base.map((row) => Int8Array.from(row));
    for (let r = 0; r < size; r++) {
      for (let c = 0; c < size; c++) {
        if (!reserved[r][c] && maskBit(mask, r, c)) candidate[r][c] ^= 1;
      }
    }
    writeFormatInfo(candidate, mask);
    const s = penaltyScore(candidate);
    if (s < bestScore) {
      bestScore = s;
      bestMask = mask;
      bestGrid = candidate;
    }
  }
  void bestMask;

  const margin = 2;
  const total = size + margin * 2;
  const paths: string[] = [];
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      if (bestGrid[r][c]) paths.push(`M${c + margin},${r + margin}h1v1h-1z`);
    }
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${total} ${total}" shape-rendering="crispEdges"><rect width="${total}" height="${total}" fill="#fff"/><path d="${paths.join("")}" fill="#000"/></svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}
