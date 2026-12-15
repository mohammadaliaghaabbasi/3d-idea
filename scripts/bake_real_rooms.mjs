#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { fileURLToPath } from "node:url";
import * as esbuild from "esbuild";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PROJECT_ROOT = path.resolve(__dirname, "..");
const PUBLIC_DIR = path.join(PROJECT_ROOT, "public");
const V1_ASSETS = path.join(PUBLIC_DIR, "labs/engine-v1/assets");
const VENDOR_DIR = path.join(PUBLIC_DIR, "labs/engine-v1/vendor");
const SPLATS_OUT = path.join(PUBLIC_DIR, "assets/splats");
const DATA_OUT = path.join(PUBLIC_DIR, "data");
const ROOMS_DB_PATH = path.join(DATA_OUT, "rooms_db.json");

const UNIFIED_SPACES_PATH = path.join(DATA_OUT, "unified_spaces.json");

const MORADI_ROOMS = [
  {
    id: "moradi_main1",
    room_type: "living_room",
    fa: "پذیرایی اصلی ۱ (خانه‌ی مرادی)",
    en: "Moradi Main Living 1",
    shortFa: "پذیرایی ۱",
    descFa: "نمای اول سالن پذیرایی واقعی خانه با پنجره بزرگ حیاط، مبل کلاسیک و سه صندلی طلایی.",
    descEn: "Primary living hall viewpoint with large courtyard window and classic seating.",
    floor: "carpet",
    preferredPlan: "rectangular",
    facing: 0.25,
    nextPortal: { target: "moradi_main3", fraction: 0.25 },
    worldPos: [4.6, 0.2],
    yawDeg: -90,
    dims: { width: 5.4, depth: 5.2, height: 2.9 },
    neighbors: ["moradi_main2", "moradi_main3"],
  },
  {
    id: "moradi_main2",
    room_type: "living_room",
    fa: "پذیرایی ۲ (فویه ورودی)",
    en: "Moradi Main Living 2 (Foyer)",
    shortFa: "فویه ورودی",
    descFa: "فضای ورودی خانه با نیمکت قوسی، درب شیشه‌ای حیاط و دید باز به سالن پذیرایی.",
    descEn: "Entry foyer looking into the main living hall.",
    floor: "carpet",
    preferredPlan: "recessed_hall",
    facing: 0.45,
    nextPortal: { target: "moradi_main1", fraction: 0.45 },
    worldPos: [5.8, 4.1],
    yawDeg: -90,
    dims: { width: 3.0, depth: 2.8, height: 2.9 },
    neighbors: ["moradi_main1", "moradi_main3"],
  },
  {
    id: "moradi_main3",
    room_type: "living_room",
    fa: "پذیرایی ۳ (محور مرکزی و قوس)",
    en: "Moradi Main Living 3 (Center)",
    shortFa: "مرکز سالن",
    descFa: "بخش میانی سالن مشرف به طاق آشپزخانه، پذیرایی پنجره و نشیمن تلویزیون.",
    descEn: "Central living hall connecting window seating, kitchen arch, and TV lounge.",
    floor: "carpet",
    preferredPlan: "rectangular",
    facing: 0.28,
    nextPortal: { target: "moradi_kit1", fraction: 0.30 },
    worldPos: [0.2, 0.2],
    yawDeg: -86,
    dims: { width: 5.2, depth: 4.8, height: 2.9 },
    neighbors: ["moradi_main1", "moradi_main2", "moradi_main4", "moradi_kit1"],
  },
  {
    id: "moradi_main4",
    room_type: "living_room",
    fa: "پذیرایی ۴ (نشیمن TV و راهرو خواب‌ها)",
    en: "Moradi Main Living 4 (TV & Corridor)",
    shortFa: "نشیمن TV",
    descFa: "نشیمن تلویزیون با مبل قوسی کرم و دیوار زیتونی مشرف به درب اتاق‌های خواب.",
    descEn: "TV lounge and corridor wall leading to the three bedrooms.",
    floor: "carpet",
    preferredPlan: "l_shaped",
    facing: 0.50,
    nextPortal: { target: "moradi_bed1b", fraction: 0.94 },
    worldPos: [-3.6, 1.8],
    yawDeg: -158,
    dims: { width: 4.8, depth: 4.8, height: 2.9 },
    neighbors: ["moradi_main3", "moradi_kit1", "moradi_bed1b", "moradi_bed2a", "moradi_bed3a"],
  },
  {
    id: "moradi_kit1",
    room_type: "kitchen",
    fa: "آشپزخانه ۱ (کانتر جزیره)",
    en: "Moradi Kitchen 1",
    shortFa: "آشپزخانه ۱",
    descFa: "نمای اول آشپزخانه با کانتر مرمر، کابینت قهوه‌ای و دید مستقیم به سالن.",
    descEn: "Kitchen island entrance looking out through the archway to the living hall.",
    floor: "tile",
    preferredPlan: "rectangular",
    facing: 0.75,
    nextPortal: { target: "moradi_main3", fraction: 0.985 },
    worldPos: [-2.2, -2.4],
    yawDeg: -90,
    dims: { width: 3.8, depth: 4.4, height: 2.85 },
    neighbors: ["moradi_main3", "moradi_main4", "moradi_kit2"],
  },
  {
    id: "moradi_kit2",
    room_type: "kitchen",
    fa: "آشپزخانه ۲ (میز ناهارخوری)",
    en: "Moradi Kitchen 2",
    shortFa: "آشپزخانه ۲",
    descFa: "بخش داخلی آشپزخانه شامل میز بیضی ناهارخوری و فضای پخت.",
    descEn: "Inner kitchen dining zone with veined-marble oval table and appliances.",
    floor: "tile",
    preferredPlan: "rectangular",
    facing: 0.70,
    nextPortal: { target: "moradi_kit1", fraction: 0.72 },
    worldPos: [-3.6, -2.6],
    yawDeg: -90,
    dims: { width: 3.4, depth: 4.0, height: 2.85 },
    neighbors: ["moradi_kit1", "moradi_main3"],
  },
  {
    id: "moradi_bed1a",
    room_type: "bedroom",
    fa: "اتاق خواب اول (زاویه‌ی کنار تخت و پنجره)",
    en: "Moradi Bedroom 1A",
    shortFa: "خواب ۱ (تخت)",
    descFa: "نمای اول اتاق خواب مستر کنار تخت و پنجره قدی رو به غرب.",
    descEn: "Master bedroom interior viewpoint beside bed, nightstand and west window.",
    floor: "carpet",
    preferredPlan: "rectangular",
    facing: 0.50,
    nextPortal: { target: "moradi_bed1b", fraction: 0.28 },
    worldPos: [-8.2, 2.0],
    yawDeg: 90,
    dims: { width: 4.2, depth: 3.8, height: 2.85 },
    neighbors: ["moradi_bed1b", "moradi_main4"],
  },
  {
    id: "moradi_bed1b",
    room_type: "bedroom",
    fa: "اتاق خواب اول (زاویه‌ی ورودی و آینه)",
    en: "Moradi Bedroom 1B",
    shortFa: "خواب ۱ (ورودی)",
    descFa: "زاویه‌ی دوم اتاق خواب مستر رو به راهرو و میز آرایش و درب سرویس.",
    descEn: "Secondary viewpoint in master bedroom near entry corridor and vanity mirror.",
    floor: "carpet",
    preferredPlan: "rectangular",
    facing: 0.80,
    nextPortal: { target: "moradi_main4", fraction: 0.19 },
    worldPos: [-6.8, 2.2],
    yawDeg: 85,
    dims: { width: 3.8, depth: 3.8, height: 2.85 },
    neighbors: ["moradi_bed1a", "moradi_main4"],
  },
  {
    id: "moradi_bed2a",
    room_type: "bedroom",
    fa: "اتاق خواب دوم",
    en: "Moradi Bedroom 2",
    shortFa: "خواب ۲",
    descFa: "اتاق خواب دوم با نور طبیعی پنجره، میز تحریر و فضای میانی قابل حرکت.",
    descEn: "Second bedroom with natural window light, study desk and open floor.",
    floor: "carpet",
    preferredPlan: "rectangular",
    facing: 0.25,
    nextPortal: { target: "moradi_main4", fraction: 0.67 },
    worldPos: [-5.4, 5.2],
    yawDeg: 10,
    dims: { width: 3.8, depth: 3.8, height: 2.85 },
    neighbors: ["moradi_main4", "moradi_bed3a"],
  },
  {
    id: "moradi_bed3a",
    room_type: "bedroom",
    fa: "اتاق خواب سوم",
    en: "Moradi Bedroom 3",
    shortFa: "خواب ۳",
    descFa: "اتاق خواب سوم با کمد سرتاسری و درب شیشه‌ای مشرف به حیاط.",
    descEn: "Third bedroom with full-height wardrobe and courtyard glass door.",
    floor: "carpet",
    preferredPlan: "rectangular",
    facing: 0.25,
    nextPortal: { target: "moradi_main4", fraction: 0.02 },
    worldPos: [-1.8, 5.0],
    yawDeg: 90,
    dims: { width: 3.8, depth: 3.8, height: 2.85 },
    neighbors: ["moradi_main4", "moradi_bed2a"],
  },
];

const POLYHAVEN_SPLAT_SCENES = ["cabin", "comfy_cafe", "art_studio"];

async function loadSparkTranscoder() {
  const bundlePath = "/tmp/spark-node-baker.mjs";
  await esbuild.build({
    stdin: {
      contents: `export { transcodeSpz } from "${path.join(VENDOR_DIR, "spark-2.4.0/spark.module.min.js")}";`,
      resolveDir: VENDOR_DIR,
      loader: "js",
    },
    bundle: true,
    format: "esm",
    outfile: bundlePath,
    alias: {
      three: path.join(VENDOR_DIR, "three-0.180.0.module.min.js"),
      "three/addons": path.join(VENDOR_DIR, "three-addons"),
    },
  });
  return await import(bundlePath);
}

/**
 * Create a strided SPZ v2 gzipped buffer from an uncompressed SPZ v2 buffer.
 */
function strideSpzV2(raw, stride) {
  const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
  const count = dv.getUint32(8, true);
  const shDegree = raw[12];
  const frac = raw[13];
  const flags = raw[14];
  const res = raw[15];

  const newCount = Math.floor((count + stride - 1) / stride);
  const posOff = 16;
  const alphaOff = posOff + count * 9;
  const colOff = alphaOff + count;
  const scaleOff = colOff + count * 3;
  const rotOff = scaleOff + count * 3;

  const outSize = 16 + newCount * 19;
  const out = new Uint8Array(outSize);
  const odv = new DataView(out.buffer);
  odv.setUint32(0, 0x5053474e, true);
  odv.setUint32(4, 2, true);
  odv.setUint32(8, newCount, true);
  out[12] = shDegree;
  out[13] = frac;
  out[14] = flags;
  out[15] = res;

  const nPosOff = 16;
  const nAlphaOff = nPosOff + newCount * 9;
  const nColOff = nAlphaOff + newCount;
  const nScaleOff = nColOff + newCount * 3;
  const nRotOff = nScaleOff + newCount * 3;

  let k = 0;
  for (let i = 0; i < count; i += stride) {
    out.set(raw.subarray(posOff + i * 9, posOff + i * 9 + 9), nPosOff + k * 9);
    out[nAlphaOff + k] = raw[alphaOff + i];
    out.set(raw.subarray(colOff + i * 3, colOff + i * 3 + 3), nColOff + k * 3);
    out.set(raw.subarray(scaleOff + i * 3, scaleOff + i * 3 + 3), nScaleOff + k * 3);
    out.set(raw.subarray(rotOff + i * 3, rotOff + i * 3 + 3), nRotOff + k * 3);
    k++;
  }

  return zlib.gzipSync(out, { level: 6 });
}

function percentile(sortedArr, q, fallback) {
  if (!sortedArr || !sortedArr.length) return fallback;
  const idx = Math.min(sortedArr.length - 1, Math.max(0, Math.floor(sortedArr.length * q)));
  return sortedArr[idx];
}

/**
 * Compute polygon area (m²), perimeter (m), and orthogonal wall metadata from a 2D polygon [[x,z], ...]
 */
function buildFloorplanMetadata(polygon, yawRad, planType) {
  let area2 = 0;
  let perimeter = 0;
  const walls = [];
  const n = polygon.length;

  const cosY = Math.cos(-yawRad);
  const sinY = Math.sin(-yawRad);

  for (let i = 0; i < n; i++) {
    const a = polygon[i];
    const b = polygon[(i + 1) % n];
    area2 += a[0] * b[1] - b[0] * a[1];
    const dx = b[0] - a[0];
    const dz = b[1] - a[1];
    const len = Math.hypot(dx, dz);
    perimeter += len;

    // Determine whether this edge is aligned with local X or local Z axis
    const ldx = dx * cosY - dz * sinY;
    const ldz = dx * sinY + dz * cosY;
    const orientation = Math.abs(ldx) >= Math.abs(ldz) ? "x" : "z";

    // Inward-pointing unit normal (assuming CCW or CW winding, point toward origin)
    let nx = -dz / (len || 1);
    let nz = dx / (len || 1);
    const midX = (a[0] + b[0]) * 0.5;
    const midZ = (a[1] + b[1]) * 0.5;
    if (nx * -midX + nz * -midZ < 0) {
      nx = -nx;
      nz = -nz;
    }

    walls.push({
      id: `wall_${i + 1}`,
      orientation,
      start: [Number(a[0].toFixed(3)), Number(a[1].toFixed(3))],
      end: [Number(b[0].toFixed(3)), Number(b[1].toFixed(3))],
      length_m: Number(len.toFixed(2)),
      normal: [Number(nx.toFixed(3)), Number(nz.toFixed(3))],
    });
  }

  const labelMap = {
    rectangular: { fa: "پلان مستطیلی ارتوگونال", en: "Orthogonal Rectangular Plan" },
    l_shaped: { fa: "پلان L-شکل معماری", en: "Architectural L-Shaped Plan" },
    recessed_hall: { fa: "پلان تالار و نشیمن چندبخشی", en: "Multi-Bay Architectural Hall" },
  };

  return {
    plan_type: planType,
    plan_label: labelMap[planType] || labelMap.rectangular,
    yaw_deg: Number(((yawRad * 180) / Math.PI).toFixed(1)),
    area_m2: Number((Math.abs(area2) * 0.5).toFixed(2)),
    perimeter_m: Number(perimeter.toFixed(2)),
    wall_count: walls.length,
    floor_polygon: polygon,
    walls,
  };
}

/**
 * Extract Manhattan / Orthogonal Architectural Floorplan from 2D wall sample points (x, z)
 */
function extractManhattanFloorplanFromPoints(wallPts, preferredPlan = "auto") {
  // 1. Estimate dominant Manhattan orientation in [-pi/8, pi/8] around room axes
  let bestYaw = 0;
  let bestScore = -1;
  const BIN = 0.18;

  for (let deg = -22; deg <= 22; deg += 2) {
    const rad = (deg * Math.PI) / 180;
    const c = Math.cos(rad);
    const s = Math.sin(rad);
    const histU = new Map();
    const histV = new Map();
    for (let i = 0; i < wallPts.length; i += 2) {
      const [x, z] = wallPts[i];
      const u = x * c + z * s;
      const v = -x * s + z * c;
      const bu = Math.round(u / BIN);
      const bv = Math.round(v / BIN);
      histU.set(bu, (histU.get(bu) || 0) + 1);
      histV.set(bv, (histV.get(bv) || 0) + 1);
    }
    let score = 0;
    for (const v of histU.values()) score += v * v;
    for (const v of histV.values()) score += v * v;
    if (score > bestScore) {
      bestScore = score;
      bestYaw = rad;
    }
  }

  const cosY = Math.cos(bestYaw);
  const sinY = Math.sin(bestYaw);
  const toWorld = (u, v) => [
    Number((u * cosY - v * sinY).toFixed(3)),
    Number((u * sinY + v * cosY).toFixed(3)),
  ];

  // 2. Transform wall points into Manhattan room coordinates (u, v)
  const posU = [];
  const negU = [];
  const posV = [];
  const negV = [];
  const quadU = [[], [], [], []]; // 0:(+u,+v), 1:(-u,+v), 2:(-u,-v), 3:(+u,-v)
  const quadV = [[], [], [], []];

  for (const [x, z] of wallPts) {
    const u = x * cosY + z * sinY;
    const v = -x * sinY + z * cosY;
    if (Math.abs(v) < 1.35) {
      if (u > 0.8) posU.push(u);
      if (u < -0.8) negU.push(-u);
    }
    if (Math.abs(u) < 1.35) {
      if (v > 0.8) posV.push(v);
      if (v < -0.8) negV.push(-v);
    }
    const q = u >= 0 ? (v >= 0 ? 0 : 3) : v >= 0 ? 1 : 2;
    quadU[q].push(Math.abs(u));
    quadV[q].push(Math.abs(v));
  }

  posU.sort((a, b) => a - b);
  negU.sort((a, b) => a - b);
  posV.sort((a, b) => a - b);
  negV.sort((a, b) => a - b);

  // Outer Manhattan wall distances in metres (calibrated for indoor architectural rooms)
  const clampWall = (d, minD = 2.35, maxD = 3.85) =>
    Number(Math.max(minD, Math.min(maxD, d)).toFixed(2));

  const uMax = clampWall(percentile(posU, 0.78, 3.05) - 0.15);
  const uMin = -clampWall(percentile(negU, 0.78, 2.95) - 0.15);
  const vMax = clampWall(percentile(posV, 0.78, 3.25) - 0.15);
  const vMin = -clampWall(percentile(negV, 0.78, 3.05) - 0.15);

  // Check quadrant depths to detect L-shape corner cut or hallway extension
  const qDepth = [0, 1, 2, 3].map((q) => {
    const su = quadU[q].sort((a, b) => a - b);
    const sv = quadV[q].sort((a, b) => a - b);
    return {
      q,
      u: percentile(su, 0.65, 2.7),
      v: percentile(sv, 0.65, 2.7),
      score: percentile(su, 0.65, 2.7) + percentile(sv, 0.65, 2.7),
    };
  });
  qDepth.sort((a, b) => a.score - b.score);
  const shallowestQ = qDepth[0].q;

  let localPoly = [];
  let planType = preferredPlan;
  if (planType === "auto") {
    const ratio = qDepth[0].score / (qDepth[3].score || 1);
    planType = ratio < 0.82 ? "l_shaped" : "rectangular";
  }

  if (planType === "l_shaped") {
    // 6-vertex Orthogonal L-Shaped Architectural Floorplan (all 90° corners, contains origin)
    const stepU = Number((uMax * 0.46).toFixed(2));
    const stepV = Number((vMax * 0.44).toFixed(2));
    if (shallowestQ === 0) {
      // Notch in (+u, +v) quadrant
      localPoly = [
        [uMin, vMin],
        [uMax, vMin],
        [uMax, stepV],
        [stepU, stepV],
        [stepU, vMax],
        [uMin, vMax],
      ];
    } else if (shallowestQ === 1) {
      // Notch in (-u, +v) quadrant
      localPoly = [
        [uMin, vMin],
        [uMax, vMin],
        [uMax, vMax],
        [-stepU, vMax],
        [-stepU, stepV],
        [uMin, stepV],
      ];
    } else if (shallowestQ === 2) {
      // Notch in (-u, -v) quadrant
      localPoly = [
        [-stepU, vMin],
        [uMax, vMin],
        [uMax, vMax],
        [uMin, vMax],
        [uMin, -stepV],
        [-stepU, -stepV],
      ];
    } else {
      // Notch in (+u, -v) quadrant
      localPoly = [
        [uMin, vMin],
        [stepU, vMin],
        [stepU, -stepV],
        [uMax, -stepV],
        [uMax, vMax],
        [uMin, vMax],
      ];
    }
  } else if (planType === "recessed_hall") {
    // 8-vertex Orthogonal T/Hallway Alcove Plan (main hall + doorway/corridor bay, all 90° corners)
    const bayU = Number((uMax * 0.56).toFixed(2));
    const bayV = Number((vMax + 0.72).toFixed(2));
    localPoly = [
      [uMin, vMin],
      [uMax, vMin],
      [uMax, vMax],
      [bayU, vMax],
      [bayU, bayV],
      [-bayU, bayV],
      [-bayU, vMax],
      [uMin, vMax],
    ];
  } else {
    // 4-vertex Orthogonal Rectangular Architectural Plan
    planType = "rectangular";
    localPoly = [
      [uMin, vMin],
      [uMax, vMin],
      [uMax, vMax],
      [uMin, vMax],
    ];
  }

  const polygon = localPoly.map(([u, v]) => toWorld(u, v));
  const geometry = buildFloorplanMetadata(polygon, bestYaw, planType);

  let minX = 1e9,
    maxX = -1e9,
    minZ = 1e9,
    maxZ = -1e9;
  for (const [px, pz] of polygon) {
    if (px < minX) minX = px;
    if (px > maxX) maxX = px;
    if (pz < minZ) minZ = pz;
    if (pz > maxZ) maxZ = pz;
  }

  const avgSafeR = Number(
    ((Math.abs(uMax) + Math.abs(uMin) + Math.abs(vMax) + Math.abs(vMin)) / 4).toFixed(2)
  );
  const minSafeR = Number(
    Math.min(Math.abs(uMax), Math.abs(uMin), Math.abs(vMax), Math.abs(vMin)).toFixed(2)
  );

  return {
    polygon,
    geometry,
    yawRad: bestYaw,
    bounds: {
      minX: Number(minX.toFixed(2)),
      maxX: Number(maxX.toFixed(2)),
      minZ: Number(minZ.toFixed(2)),
      maxZ: Number(maxZ.toFixed(2)),
    },
    avgSafeR,
    minSafeR,
  };
}

/**
 * Extract 96x192 ERP depth sphere + Manhattan Architectural Floorplan from SPZ v2 points.
 */
function analyzeSpzGeometry(raw, preferredPlan = "auto") {
  const dv = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
  const count = dv.getUint32(8, true);
  const frac = raw[13];
  const scaleFixed = 1 / (1 << frac);

  const H = 96;
  const W = 192;
  const depthGrid = new Float32Array(H * W);
  depthGrid.fill(999.0);

  const wallPts = [];

  let o = 16;
  const TWO_PI = Math.PI * 2;
  for (let i = 0; i < count; i++) {
    let vx = raw[o] | (raw[o + 1] << 8) | (raw[o + 2] << 16);
    if (vx >= 0x800000) vx -= 0x1000000;
    let vy = raw[o + 3] | (raw[o + 4] << 8) | (raw[o + 5] << 16);
    if (vy >= 0x800000) vy -= 0x1000000;
    let vz = raw[o + 6] | (raw[o + 7] << 8) | (raw[o + 8] << 16);
    if (vz >= 0x800000) vz -= 0x1000000;
    o += 9;

    const x = vx * scaleFixed;
    const y = vy * scaleFixed;
    const z = vz * scaleFixed;
    const d = Math.hypot(x, y, z);
    if (d < 0.25 || d > 45.0) continue;

    // ERP depth bin (matches holefill.js convention)
    const theta = Math.acos(Math.max(-1, Math.min(1, y / d)));
    const phi = Math.atan2(x, z);
    const v = Math.min(H - 1, Math.max(0, Math.floor((theta / Math.PI) * H)));
    const u = Math.min(W - 1, Math.max(0, Math.floor(((phi + Math.PI) / TWO_PI) * W)));
    const idx = v * W + u;
    if (d < depthGrid[idx]) depthGrid[idx] = d;

    // Collect horizontal wall points in the upper wall band (above furniture)
    if (i % 3 === 0 && y > 0.12 && y < 1.35) {
      const rxz = Math.hypot(x, z);
      if (rxz > 0.9 && rxz < 11.5) {
        wallPts.push([x, z]);
      }
    }
  }

  // Fill any empty ERP depth cells by neighbor averaging (3 passes)
  for (let pass = 0; pass < 3; pass++) {
    const copy = new Float32Array(depthGrid);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const idx = y * W + x;
        if (copy[idx] < 900) continue;
        let sum = 0;
        let cnt = 0;
        for (let dy = -1; dy <= 1; dy++) {
          const yy = y + dy;
          if (yy < 0 || yy >= H) continue;
          for (let dx = -1; dx <= 1; dx++) {
            const xx = (x + dx + W) % W;
            const val = copy[yy * W + xx];
            if (val < 900) {
              sum += val;
              cnt++;
            }
          }
        }
        if (cnt > 0) depthGrid[idx] = sum / cnt;
      }
    }
  }
  for (let i = 0; i < depthGrid.length; i++) {
    if (depthGrid[i] > 900) depthGrid[i] = 4.0;
  }

  const depthBuf = Buffer.alloc(4 + W * H * 4);
  depthBuf.writeUInt16LE(W, 0);
  depthBuf.writeUInt16LE(H, 2);
  new Float32Array(depthBuf.buffer, depthBuf.byteOffset + 4, W * H).set(depthGrid);

  const plan = extractManhattanFloorplanFromPoints(wallPts, preferredPlan);

  return {
    count,
    depthBuf,
    depthGrid,
    W,
    H,
    polygon: plan.polygon,
    geometry: plan.geometry,
    yawRad: plan.yawRad,
    bounds: plan.bounds,
    avgSafeR: plan.avgSafeR,
    minSafeR: plan.minSafeR,
  };
}

/**
 * Ray-cast from (0,0) in direction (dx, dz) against the architectural polygon edges
 * to find exact wall distance in that direction.
 */
function rayDistanceToPolygon(dx, dz, polygon) {
  let bestT = 2.8;
  const n = polygon.length;
  for (let i = 0; i < n; i++) {
    const [x1, z1] = polygon[i];
    const [x2, z2] = polygon[(i + 1) % n];
    const ex = x2 - x1;
    const ez = z2 - z1;
    const det = dx * ez - dz * ex;
    if (Math.abs(det) < 1e-6) continue;
    const t = (x1 * ez - z1 * ex) / det;
    const u = (x1 * dz - z1 * dx) / det;
    if (t > 0.2 && u >= -1e-4 && u <= 1.0001) {
      if (t < bestT) bestT = t;
    }
  }
  return bestT;
}

function labelForObstacle(roomType, h, index) {
  if (roomType === "kitchen") {
    return index === 0
      ? { en: "Kitchen Counter", fa: "کانتر آشپزخانه" }
      : { en: "Cabinet / Island", fa: "کابینت و میز کار" };
  }
  if (roomType === "bedroom") {
    return h >= 1.0
      ? { en: "Wardrobe", fa: "کمد دیواری" }
      : { en: "Bed / Side Table", fa: "تخت و میز کنار" };
  }
  if (h < 0.65) return { en: "Coffee Table", fa: "میز جلو مبلی" };
  if (h < 0.92) return { en: "Sofa / Chair", fa: "مبل و صندلی" };
  return { en: "Console / Divider", fa: "کنسول و دکور" };
}

/**
 * Extract foreground furniture boxes from the calibrated ERP depth sphere
 * aligned with the room's dominant architectural orientation.
 */
function extractFurnitureObstacles(depthGrid, W, H, roomType, polygon, yawRad = 0, clearPortalPos = null) {
  const TWO_PI = Math.PI * 2;
  const wallR = new Float32Array(W);
  for (let u = 0; u < W; u++) {
    const vals = [];
    for (let v = 32; v <= 45; v++) {
      const theta = ((v + 0.5) / H) * Math.PI;
      vals.push(depthGrid[v * W + u] * Math.sin(theta));
    }
    vals.sort((a, b) => a - b);
    wallR[u] = vals[Math.floor(vals.length * 0.7)];
  }

  const CELL = 0.25;
  const grid = new Map();
  for (let v = 48; v < 78; v++) {
    const theta = ((v + 0.5) / H) * Math.PI;
    const sinT = Math.sin(theta);
    const cosT = Math.cos(theta);
    for (let u = 0; u < W; u++) {
      const phi = ((u + 0.5) / W) * TWO_PI;
      const d = depthGrid[v * W + u];
      const rxz = d * sinT;
      const yCam = d * cosT;
      if (rxz > 0.72 && rxz < Math.min(5.6, wallR[u] * 0.82) && yCam > -1.32 && yCam < -0.15) {
        const x = rxz * Math.cos(phi);
        const z = rxz * Math.sin(phi);
        const gx = Math.round(x / CELL);
        const gz = Math.round(z / CELL);
        const k = `${gx},${gz}`;
        let cell = grid.get(k);
        if (!cell) {
          cell = { gx, gz, cnt: 0, sx: 0, sz: 0, maxY: -9 };
          grid.set(k, cell);
        }
        cell.cnt++;
        cell.sx += x;
        cell.sz += z;
        if (yCam > cell.maxY) cell.maxY = yCam;
      }
    }
  }

  const dense = [...grid.values()].filter((b) => b.cnt >= 2);
  const visited = new Set();
  const byKey = new Map(dense.map((b) => [`${b.gx},${b.gz}`, b]));
  const clusters = [];

  for (const b of dense) {
    const sk = `${b.gx},${b.gz}`;
    if (visited.has(sk)) continue;
    const q = [b];
    visited.add(sk);
    const comp = [];
    while (q.length) {
      const c = q.pop();
      comp.push(c);
      for (let dx = -1; dx <= 1; dx++) {
        for (let dz = -1; dz <= 1; dz++) {
          if (!dx && !dz) continue;
          const nk = `${c.gx + dx},${c.gz + dz}`;
          if (!visited.has(nk) && byKey.has(nk)) {
            visited.add(nk);
            q.push(byKey.get(nk));
          }
        }
      }
    }
    const pts = comp.reduce((a, c) => a + c.cnt, 0);
    if (pts < 4) continue;

    let minX = 1e9,
      maxX = -1e9,
      minZ = 1e9,
      maxZ = -1e9,
      maxY = -9;
    for (const c of comp) {
      const cx = c.sx / c.cnt;
      const cz = c.sz / c.cnt;
      if (cx < minX) minX = cx;
      if (cx > maxX) maxX = cx;
      if (cz < minZ) minZ = cz;
      if (cz > maxZ) maxZ = cz;
      if (c.maxY > maxY) maxY = c.maxY;
    }

    let cx = (minX + maxX) / 2;
    let cz = (minZ + maxZ) / 2;
    const dist = Math.hypot(cx, cz);
    if (dist < 1.25) continue;

    const dirX = cx / dist;
    const dirZ = cz / dist;
    const polyWallDist = rayDistanceToPolygon(dirX, dirZ, polygon);
    const maxObsR = Math.max(1.3, Math.min(2.2, polyWallDist * 0.72));
    if (dist > maxObsR) {
      const k = maxObsR / dist;
      cx *= k;
      cz *= k;
    }

    const hw = Math.min(0.55, Math.max(0.28, (maxX - minX) / 2 + 0.08));
    const hd = Math.min(0.55, Math.max(0.28, (maxZ - minZ) / 2 + 0.08));
    const h = Math.max(0.55, Math.min(1.25, 1.55 + maxY));

    clusters.push({
      type: "box",
      x: Number(cx.toFixed(2)),
      z: Number(cz.toFixed(2)),
      hw: Number(hw.toFixed(2)),
      hd: Number(hd.toFixed(2)),
      h: Number(h.toFixed(2)),
      rot: Number(yawRad.toFixed(3)),
      pts,
    });
  }

  clusters.sort((a, b) => b.pts - a.pts);
  const selected = [];
  const portalLen2 = clearPortalPos ? (clearPortalPos[0] ** 2 + clearPortalPos[2] ** 2) : 0;
  for (const c of clusters) {
    if (selected.some((s) => Math.hypot(s.x - c.x, s.z - c.z) < 1.35)) continue;
    if (clearPortalPos && portalLen2 > 0.25) {
      // Keep doorway corridor clear so walking directly to an actual door is never blocked by phantom furniture
      const px = clearPortalPos[0];
      const pz = clearPortalPos[2];
      const t = Math.max(0, Math.min(1, (c.x * px + c.z * pz) / portalLen2));
      const dPath = Math.hypot(c.x - px * t, c.z - pz * t);
      if (dPath < Math.max(c.hw, c.hd) + 0.65) continue;
    }
    selected.push({
      type: c.type,
      x: c.x,
      z: c.z,
      hw: c.hw,
      hd: c.hd,
      h: c.h,
      rot: c.rot,
      label: labelForObstacle(roomType, c.h, selected.length),
      source: "depth-spz-extracted",
    });
    if (selected.length >= 3) break;
  }
  return selected;
}

/**
 * Synthesize an architectural floorplan and ERP depth mask for rooms without SPZ point clouds
 * (such as PolyHaven architectural panoramas) using their room_shape & walk bounds.
 */
function buildSyntheticRoomFloorplanAndDepth(room) {
  const b = room.walk?.bounds || { minX: -3.2, maxX: 3.2, minZ: -3.2, maxZ: 3.2 };
  const uMin = Number(Math.max(-5.2, Math.min(-2.2, b.minX)).toFixed(2));
  const uMax = Number(Math.min(5.2, Math.max(2.2, b.maxX)).toFixed(2));
  const vMin = Number(Math.max(-5.5, Math.min(-2.2, b.minZ)).toFixed(2));
  const vMax = Number(Math.min(5.5, Math.max(2.2, b.maxZ)).toFixed(2));

  let polygon;
  let planType = "rectangular";
  if (room.room_type === "hallway" || room.id.includes("corridor")) {
    planType = "recessed_hall";
    const bayU = Number((uMax * 0.58).toFixed(2));
    const bayV = Number((vMax + 0.85).toFixed(2));
    polygon = [
      [uMin, vMin],
      [uMax, vMin],
      [uMax, vMax],
      [bayU, vMax],
      [bayU, bayV],
      [-bayU, bayV],
      [-bayU, vMax],
      [uMin, vMax],
    ];
  } else if (room.id.includes("lounge") || room.id.includes("cafe") || room.id.includes("cellar")) {
    planType = "l_shaped";
    const stepU = Number((uMax * 0.48).toFixed(2));
    const stepV = Number((vMax * 0.45).toFixed(2));
    polygon = [
      [uMin, vMin],
      [uMax, vMin],
      [uMax, stepV],
      [stepU, stepV],
      [stepU, vMax],
      [uMin, vMax],
    ];
  } else {
    polygon = [
      [uMin, vMin],
      [uMax, vMin],
      [uMax, vMax],
      [uMin, vMax],
    ];
  }

  const geometry = buildFloorplanMetadata(polygon, 0, planType);

  // Build calibrated 192x96 ERP depth grid from the planar room box
  const W = 192;
  const H = 96;
  const depthGrid = new Float32Array(W * H);
  const ceilH = (room.room_shape?.height || 3.2) - (room.camera?.y || 1.6);
  const floorH = -(room.camera?.y || 1.6);
  const TWO_PI = Math.PI * 2;

  for (let v = 0; v < H; v++) {
    const theta = ((v + 0.5) / H) * Math.PI;
    const sinT = Math.sin(theta);
    const cosT = Math.cos(theta);
    for (let u = 0; u < W; u++) {
      const phi = ((u + 0.5) / W) * TWO_PI - Math.PI;
      const dx = sinT * Math.sin(phi);
      const dy = cosT;
      const dz = sinT * Math.cos(phi);

      const tWall = rayDistanceToPolygon(dx, dz, polygon);
      let tVert = 999;
      if (dy > 1e-4) tVert = ceilH / dy;
      else if (dy < -1e-4) tVert = floorH / dy;

      depthGrid[v * W + u] = Math.max(0.5, Math.min(25.0, Math.min(tWall, tVert)));
    }
  }

  const depthBuf = Buffer.alloc(4 + W * H * 4);
  depthBuf.writeUInt16LE(W, 0);
  depthBuf.writeUInt16LE(H, 2);
  new Float32Array(depthBuf.buffer, depthBuf.byteOffset + 4, W * H).set(depthGrid);

  return {
    polygon,
    geometry,
    depthBuf,
    bounds: { minX: uMin, maxX: uMax, minZ: vMin, maxZ: vMax },
    avgSafeR: Number(((Math.abs(uMin) + Math.abs(uMax) + Math.abs(vMin) + Math.abs(vMax)) / 4).toFixed(2)),
    minSafeR: Number(Math.min(Math.abs(uMin), Math.abs(uMax), Math.abs(vMin), Math.abs(vMax)).toFixed(2)),
  };
}

function findSourceSpz(id) {
  const candidates = [
    `${id}_splat_v12.spz`,
    `${id}_splat_v11.spz`,
    `${id}_splat.spz`,
  ];
  for (const fn of candidates) {
    const p = path.join(V1_ASSETS, fn);
    if (fs.existsSync(p)) return p;
  }
  return null;
}

async function main() {
  fs.mkdirSync(SPLATS_OUT, { recursive: true });
  const { transcodeSpz } = await loadSparkTranscoder();
  const db = JSON.parse(fs.readFileSync(ROOMS_DB_PATH, "utf-8"));
  const roomsById = new Map(db.rooms.map((r) => [r.id, r]));

  const allTargets = [
    ...POLYHAVEN_SPLAT_SCENES.map((id) => ({ id, kind: "polyhaven" })),
    ...MORADI_ROOMS.map((m) => ({ id: m.id, kind: "moradi", meta: m })),
  ];

  for (const item of allTargets) {
    const srcPath = findSourceSpz(item.id);
    if (!srcPath) {
      console.warn(`[skip] no SPZ found for ${item.id}`);
      continue;
    }

    const srcBytes = fs.readFileSync(srcPath);
    const transcoded = await transcodeSpz({
      inputs: [{ fileBytes: new Uint8Array(srcBytes) }],
      maxSh: 0,
      fractionalBits: 12,
      version: 2,
    });
    const rawV2 = zlib.gunzipSync(transcoded.fileBytes);
    const preferredPlan = item.meta?.preferredPlan || "auto";
    const geom = analyzeSpzGeometry(rawV2, preferredPlan);

    // Write lod0 (full) and lod1 (2x stride for snappy loading on average GPUs)
    const lod0Path = path.join(SPLATS_OUT, `${item.id}_lod0.spz`);
    const lod1Path = path.join(SPLATS_OUT, `${item.id}_lod1.spz`);
    const lod0Gz = Buffer.from(transcoded.fileBytes);
    const lod1Gz = strideSpzV2(rawV2, 2);
    fs.writeFileSync(lod0Path, lod0Gz);
    fs.writeFileSync(lod1Path, lod1Gz);

    // Write depth mask for holefill.js
    const depthPath = path.join(DATA_OUT, `${item.id}_depth.bin`);
    fs.writeFileSync(depthPath, geom.depthBuf);

    const lod1Count = Math.floor((geom.count + 1) / 2);
    const appearance = {
      mode: "splat",
      container: "spz/2",
      asset: `assets/splats/${item.id}_lod1.spz`,
      depthMask: `data/${item.id}_depth.bin`,
      splats: geom.count,
      lods: [
        {
          level: 0,
          file: `assets/splats/${item.id}_lod0.spz`,
          points: geom.count,
          bytes: lod0Gz.length,
        },
        {
          level: 1,
          file: `assets/splats/${item.id}_lod1.spz`,
          points: lod1Count,
          bytes: lod1Gz.length,
        },
      ],
      source: path.basename(srcPath),
      engine: "walkable-truth/1.3.0-manhattan",
    };

    const walkBudget = {
      radius_5pct_m: Math.max(0.85, geom.minSafeR),
      radius_15pct_m: geom.avgSafeR,
      policy: "holefill",
    };

    if (item.kind === "polyhaven") {
      const room = roomsById.get(item.id);
      if (room) {
        room.level = "L2";
        room.appearance = appearance;
        room.walk_budget = walkBudget;
        room.geometry = geom.geometry;
        if (!room.walk) room.walk = { player_radius: 0.28, obstacles: [] };
        room.walk.bounds = geom.bounds;
        room.walk.polygon = geom.polygon;
      }
    } else {
      const m = item.meta;
      // Use calibrated architectural dimensions for Moradi rooms when available so bedrooms aren't SPZ-bloated
      if (m.dims) {
        const hw = Number((m.dims.width * 0.5).toFixed(2));
        const hd = Number((m.dims.depth * 0.5).toFixed(2));
        const polyLocal = [
          [-hw, -hd],
          [hw, -hd],
          [hw, hd],
          [-hw, hd],
        ];
        geom.polygon = polyLocal;
        geom.geometry = buildFloorplanMetadata(polyLocal, 0, m.preferredPlan || "rectangular");
        geom.bounds = { minX: -hw, maxX: hw, minZ: -hd, maxZ: hd };
        geom.yawRad = 0;
        geom.minSafeR = Number(Math.min(hw, hd).toFixed(2));
        geom.avgSafeR = Number(((hw + hd) * 0.5).toFixed(2));
      }

      // Non-mirrored SphereGeometry (scale(-1,1,1)) horizontal fraction f -> direction (+cos(2πf), sin(2πf))
      const portalAng = m.nextPortal.fraction * 2 * Math.PI;
      const dirX = Math.cos(portalAng);
      const dirZ = Math.sin(portalAng);
      const wallHitDist = rayDistanceToPolygon(dirX, dirZ, geom.polygon);
      const portalDist = Number(Math.max(1.25, wallHitDist - 0.32).toFixed(2));
      const targetMeta = MORADI_ROOMS.find((x) => x.id === m.nextPortal.target);
      const isDoorway = Boolean(targetMeta && targetMeta.room_type !== m.room_type);
      const portalPos3 = [
        Number((dirX * portalDist).toFixed(3)),
        1.35,
        Number((dirZ * portalDist).toFixed(3)),
      ];
      const autoObstacles = extractFurnitureObstacles(
        geom.depthGrid,
        geom.W,
        geom.H,
        m.room_type,
        geom.polygon,
        geom.yawRad,
        isDoorway ? portalPos3 : null
      );

      const roomObj = {
        id: m.id,
        room_type: m.room_type,
        style_tags: ["real-capture", "moradi-house", "walkable-3dgs", "manhattan-floorplan"],
        badge: { en: "Walkable 3D + Plan", fa: "پلان معماری + گشت ۳بعدی" },
        name: { en: m.en, fa: m.fa },
        description: { en: m.descEn, fa: m.descFa },
        panorama: `assets/panoramas/${m.id}.jpg`,
        panorama_size: [4096, 2048],
        preview: `assets/panoramas/${m.id}.jpg`,
        room_shape: {
          width: Number((geom.bounds.maxX - geom.bounds.minX).toFixed(2)),
          height: m.dims?.height || 2.85,
          depth: Number((geom.bounds.maxZ - geom.bounds.minZ).toFixed(2)),
        },
        camera: { x: 0.0, y: 1.55, z: 0.0 },
        initial_view: { facing: m.facing ?? 0.25 },
        portals: [
          {
            id: `${m.id}_to_${m.nextPortal.target}`,
            target_id: m.nextPortal.target,
            origin: isDoorway ? "spz_walkable_doorway" : "spz_internal_viewpoint",
            is_doorway: isDoorway,
            fraction: m.nextPortal.fraction,
            pitch: -5.0,
            distance: portalDist,
            position: [
              Number((dirX * portalDist).toFixed(3)),
              1.35,
              Number((dirZ * portalDist).toFixed(3)),
            ],
          },
        ],
        floor_material: m.floor,
        audio: { ambient: "room_tone", reverb: 0.25, footsteps: m.floor },
        attribution: {
          creator: "Mojtaba87",
          source: "Kuula Real Home Capture",
          license: "Owner Research Set",
          url: "https://kuula.co/profile/Mojtaba87",
        },
        source_platform: "Kuula",
        style_family: "residential",
        type_group: "moradi_house",
        level: "L2",
        unified_space_id: "moradi_house_unified",
        world_pose: {
          x: m.worldPos[0],
          z: m.worldPos[1],
          yaw_deg: m.yawDeg,
        },
        appearance,
        walk_budget: walkBudget,
        geometry: geom.geometry,
        walk: {
          player_radius: 0.28,
          bounds: geom.bounds,
          polygon: geom.polygon,
          obstacles: autoObstacles,
        },
      };

      if (roomsById.has(m.id)) {
        const idx = db.rooms.findIndex((r) => r.id === m.id);
        db.rooms[idx] = roomObj;
      } else {
        db.rooms.push(roomObj);
      }
      roomsById.set(m.id, roomObj);
    }

    console.log(
      `[baked] ${item.id}: plan=${geom.geometry.plan_type} (${geom.geometry.wall_count} walls, ${geom.geometry.area_m2}m²) | safeR=${geom.minSafeR}..${geom.avgSafeR}m`
    );
  }

  // Upgrade all remaining PolyHaven rooms so 100% of rooms have Manhattan floorplans & depth masks
  for (const room of db.rooms) {
    if (!room.panorama) continue;
    if (room.geometry && room.walk?.polygon?.length >= 4 && room.appearance?.depthMask) continue;
    const synth = buildSyntheticRoomFloorplanAndDepth(room);
    const depthRel = `data/${room.id}_depth.bin`;
    fs.writeFileSync(path.join(PUBLIC_DIR, depthRel), synth.depthBuf);

    room.geometry = synth.geometry;
    if (!room.walk) room.walk = { player_radius: 0.28, obstacles: [] };
    room.walk.bounds = synth.bounds;
    room.walk.polygon = synth.polygon;
    room.walk_budget = {
      radius_5pct_m: Math.max(0.95, synth.minSafeR),
      radius_15pct_m: synth.avgSafeR,
      policy: "holefill",
    };
    room.appearance = {
      ...(room.appearance || {}),
      mode: room.appearance?.mode || "pano",
      depthMask: depthRel,
      engine: "walkable-truth/1.3.0-manhattan",
    };
    console.log(
      `[synth-plan] ${room.id}: plan=${synth.geometry.plan_type} (${synth.geometry.wall_count} walls, ${synth.geometry.area_m2}m²)`
    );
  }

  // Build unified multi-view spatial graph for Moradi House (preserving any user-created unified spaces)
  const existingUnified = fs.existsSync(UNIFIED_SPACES_PATH)
    ? JSON.parse(fs.readFileSync(UNIFIED_SPACES_PATH, "utf-8"))
    : { unifiedSpaces: [] };

  const moradiStations = MORADI_ROOMS.map((m, idx) => {
    const hw = Number((m.dims.width * 0.5).toFixed(2));
    const hd = Number((m.dims.depth * 0.5).toFixed(2));
    const [wx, wz] = m.worldPos;
    const rad = (m.yawDeg * Math.PI) / 180;
    const cosY = Math.cos(rad);
    const sinY = Math.sin(rad);
    const cornersLocal = [
      [-hw, -hd],
      [hw, -hd],
      [hw, hd],
      [-hw, hd],
    ];
    // Standard Three.js rotY(rad): wx' = lx * cosY + lz * sinY, wz' = -lx * sinY + lz * cosY
    const polygonWorld = cornersLocal.map(([lx, lz]) => [
      Number((wx + lx * cosY + lz * sinY).toFixed(2)),
      Number((wz - lx * sinY + lz * cosY).toFixed(2)),
    ]);
    return {
      index: idx + 1,
      roomId: m.id,
      label: { fa: m.shortFa, en: m.en },
      roomType: m.room_type,
      worldPos: m.worldPos,
      yawDeg: m.yawDeg,
      dims: m.dims,
      polygonWorld,
      neighbors: m.neighbors,
      preview: `assets/panoramas/${m.id}.jpg`,
    };
  });

  const moradiZones = [
    {
      id: "living_room",
      label: { fa: "سالن پذیرایی و نشیمن یکپارچه", en: "Unified Living Hall & TV Lounge" },
      roomType: "living_room",
      stations: ["moradi_main1", "moradi_main2", "moradi_main3", "moradi_main4"],
      polygonWorld: [
        [-5.6, -0.7],
        [0.1, -0.7],
        [0.1, -2.5],
        [7.3, -2.5],
        [7.3, 5.6],
        [4.3, 5.6],
        [4.3, 2.9],
        [0.1, 2.9],
        [0.1, 3.8],
        [-5.6, 3.8],
      ],
    },
    {
      id: "kitchen",
      label: { fa: "آشپزخانه و ناهارخوری یکپارچه", en: "Unified Kitchen & Dining" },
      roomType: "kitchen",
      stations: ["moradi_kit1", "moradi_kit2"],
      polygonWorld: [
        [-5.6, -4.4],
        [0.1, -4.4],
        [0.1, 0.0],
        [-5.6, 0.0],
      ],
    },
    {
      id: "master_bedroom",
      label: { fa: "اتاق خواب مستر (یکپارچه)", en: "Unified Master Bedroom" },
      roomType: "bedroom",
      stations: ["moradi_bed1a", "moradi_bed1b"],
      polygonWorld: [
        [-10.2, -0.2],
        [-4.7, -0.2],
        [-4.7, 4.2],
        [-10.2, 4.2],
      ],
    },
    {
      id: "bedroom_2",
      label: { fa: "اتاق خواب دوم", en: "Bedroom 2" },
      roomType: "bedroom",
      stations: ["moradi_bed2a"],
      polygonWorld: [
        [-7.4, 3.3],
        [-3.7, 3.3],
        [-3.7, 7.4],
        [-7.4, 7.4],
      ],
    },
    {
      id: "bedroom_3",
      label: { fa: "اتاق خواب سوم", en: "Bedroom 3" },
      roomType: "bedroom",
      stations: ["moradi_bed3a"],
      polygonWorld: [
        [-3.7, 2.9],
        [0.1, 2.9],
        [0.1, 7.0],
        [-3.7, 7.0],
      ],
    },
  ];

  // Outer orthogonal architectural footprint enclosing the calibrated Moradi apartment wings
  const moradiOuterPolygon = [
    [-5.6, -4.4],
    [0.1, -4.4],
    [0.1, -2.5],
    [7.3, -2.5],
    [7.3, 5.6],
    [4.3, 5.6],
    [4.3, 2.9],
    [0.1, 2.9],
    [0.1, 7.0],
    [-3.7, 7.0],
    [-3.7, 7.4],
    [-7.4, 7.4],
    [-7.4, 4.2],
    [-10.2, 4.2],
    [-10.2, -0.2],
    [-5.6, -0.2],
  ];

  let mMinX = 1e9, mMaxX = -1e9, mMinZ = 1e9, mMaxZ = -1e9;
  for (const [px, pz] of moradiOuterPolygon) {
    if (px < mMinX) mMinX = px;
    if (px > mMaxX) mMaxX = px;
    if (pz < mMinZ) mMinZ = pz;
    if (pz > mMaxZ) mMaxZ = pz;
  }

  let mArea2 = 0;
  for (let i = 0; i < moradiOuterPolygon.length; i++) {
    const a = moradiOuterPolygon[i];
    const b = moradiOuterPolygon[(i + 1) % moradiOuterPolygon.length];
    mArea2 += a[0] * b[1] - b[0] * a[1];
  }

  const moradiUnified = {
    id: "moradi_house_unified",
    name: {
      fa: "نقشه یکپارچه کامل خانه‌ی مرادی (۱۰ نمای ۳۶۰ متصل)",
      en: "Moradi House Unified Spatial Map (10 Views)",
    },
    description: {
      fa: "ترکیب هم‌راستا‌شده‌ی هر ۱۰ زاویه‌ی ۳۶۰ درجه خانه مرادی (پذیرایی، فویه، آشپزخانه و ۳ اتاق خواب) در یک نقشه معماری پیوسته.",
      en: "Spatially aligned 10-viewpoint residential floorplan across living room, kitchen, and three bedrooms.",
    },
    totalAreaM2: Number((Math.abs(mArea2) * 0.5).toFixed(1)),
    bounds: { minX: mMinX, maxX: mMaxX, minZ: mMinZ, maxZ: mMaxZ },
    outerPolygon: moradiOuterPolygon,
    zones: moradiZones,
    stations: moradiStations,
    createdAt: new Date().toISOString(),
  };

  const otherUnified = (existingUnified.unifiedSpaces || []).filter(
    (u) => u.id !== "moradi_house_unified"
  );
  fs.writeFileSync(
    UNIFIED_SPACES_PATH,
    JSON.stringify({ unifiedSpaces: [moradiUnified, ...otherUnified] }, null, 2),
    "utf-8"
  );
  console.log(`Updated ${UNIFIED_SPACES_PATH} — Moradi unified map: ${moradiStations.length} stations, ${moradiUnified.totalAreaM2}m²`);

  db.generated_at = new Date().toISOString();
  db.stage = "3.3-unified-multiview-cubemap";
  fs.writeFileSync(ROOMS_DB_PATH, JSON.stringify(db, null, 2), "utf-8");
  console.log(`Updated ${ROOMS_DB_PATH} — total rooms: ${db.rooms.length}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
