#!/usr/bin/env node
/**
 * Headless Node.js test suite for tools/viewer/joint_limits.js.
 * Verifies:
 *  - Parsing of array/object limit forms and L/R mirroring
 *  - 0 deg overshoot across random quaternions (with random restQ & frameQ) for the 3 insect specs
 *  - Gimbal-lock & 180-deg edge cases (including Tibia [-5, 135])
 *  - Hierarchy-ordered enforceSkeletonLimits & per-frame clamp count
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  DEG2RAD,
  RAD2DEG,
  parseLimitRange,
  parseBoneLimits,
  mirrorLimits,
  parseSpecLimits,
  clampBoneLocalQuat,
  measureLimitOvershoot,
  enforceSkeletonLimits,
  getLastClampedCount,
} from './joint_limits.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SPECS_DIR = path.resolve(__dirname, '../../profiles');

// Deterministic PRNG (Mulberry32) for reproducible tests
function makeRng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Uniform random unit quaternion on S^3 (Shoemake)
function randomQuat(rng) {
  const u1 = rng();
  const u2 = rng() * Math.PI * 2;
  const u3 = rng() * Math.PI * 2;
  const r1 = Math.sqrt(1 - u1);
  const r2 = Math.sqrt(u1);
  const sign = rng() < 0.5 ? -1 : 1; // also test negative w hemisphere
  return {
    x: sign * r1 * Math.sin(u2),
    y: sign * r1 * Math.cos(u2),
    z: sign * r2 * Math.sin(u3),
    w: sign * r2 * Math.cos(u3),
  };
}

function axisAngleQuat(ax, ay, az, rad) {
  const s = Math.sin(rad * 0.5);
  return { x: ax * s, y: ay * s, z: az * s, w: Math.cos(rad * 0.5) };
}

function qMul(a, b) {
  return {
    x: a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
    y: a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
    z: a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
    w: a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z,
  };
}

const OVERSHOOT_TOL_DEG = 1e-6;

// --- 1. Unit tests for limit parsing & L/R mirroring ---
function testParsingAndMirroring() {
  // Array form [min, max]
  const r1 = parseLimitRange([-35, 35]);
  assert.ok(Math.abs(r1[0] - (-35 * DEG2RAD)) < 1e-12);
  assert.ok(Math.abs(r1[1] - (35 * DEG2RAD)) < 1e-12);

  // Object form { min, max }
  const r2 = parseLimitRange({ min: -5, max: 55 });
  assert.ok(Math.abs(r2[0] - (-5 * DEG2RAD)) < 1e-12);
  assert.ok(Math.abs(r2[1] - (55 * DEG2RAD)) < 1e-12);

  // Array of 3 axis ranges
  const bArr = parseBoneLimits([[-20, 25], [-35, 35], [-15, 15]]);
  assert.deepEqual(bArr.activeAxes, ['x', 'y', 'z']);
  assert.ok(Math.abs(bArr.x[0] * RAD2DEG - (-20)) < 1e-9);
  assert.ok(Math.abs(bArr.y[1] * RAD2DEG - 35) < 1e-9);
  assert.ok(Math.abs(bArr.z[0] * RAD2DEG - (-15)) < 1e-9);

  // Wing object form { flap, sweep, pitch }
  const bWing = parseBoneLimits({ flap: [-70, 70], sweep: [-25, 25], pitch: [-30, 30] }, true);
  assert.equal(bWing.isWing, true);
  assert.deepEqual(bWing.activeAxes, ['x', 'y', 'z']);
  assert.ok(Math.abs(bWing.x[1] * RAD2DEG - 30) < 1e-9); // pitch -> x
  assert.ok(Math.abs(bWing.y[1] * RAD2DEG - 25) < 1e-9); // sweep -> y
  assert.ok(Math.abs(bWing.z[1] * RAD2DEG - 70) < 1e-9); // flap  -> z

  // Mirroring asymmetric yaw/roll
  const leftJaw = parseBoneLimits({ yaw: [-5, 55], roll: [-10, 20], pitch: [-12, 15] });
  const rightJaw = mirrorLimits(leftJaw);
  assert.ok(Math.abs(rightJaw.x[0] * RAD2DEG - (-12)) < 1e-9);
  assert.ok(Math.abs(rightJaw.x[1] * RAD2DEG - 15) < 1e-9);
  assert.ok(Math.abs(rightJaw.y[0] * RAD2DEG - (-55)) < 1e-9);
  assert.ok(Math.abs(rightJaw.y[1] * RAD2DEG - 5) < 1e-9);
  assert.ok(Math.abs(rightJaw.z[0] * RAD2DEG - (-20)) < 1e-9);
  assert.ok(Math.abs(rightJaw.z[1] * RAD2DEG - 10) < 1e-9);

  // Auto-mirroring in parseSpecLimits when only _L has limits
  const synth = parseSpecLimits({
    bones: [
      { name: 'Head', parent: null, limits: { pitch: [-20, 20], yaw: [-35, 35] } },
      { name: 'Mandible_L', parent: 'Head', limits: { yaw: [-5, 55] } },
      { name: 'Mandible_R', parent: 'Head' },
    ],
  });
  assert.ok(synth.limits.Mandible_R, 'Mandible_R should auto-mirror from Mandible_L');
  assert.ok(Math.abs(synth.limits.Mandible_R.y[0] * RAD2DEG - (-55)) < 1e-9);
  assert.ok(Math.abs(synth.limits.Mandible_R.y[1] * RAD2DEG - 5) < 1e-9);

  console.log('PASS: parsing (array/object/wing) and L/R mirroring');
}

// --- 2. Spec-driven randomized quaternion overshoot tests ---
function testSpec(specFile, seed) {
  const rng = makeRng(seed);
  const spec = JSON.parse(fs.readFileSync(path.join(SPECS_DIR, specFile), 'utf8'));
  const table = parseSpecLimits(spec);
  const limitedBones = Object.keys(table.limits);
  assert.ok(limitedBones.length > 0, `${specFile}: expected parsed bone limits`);

  // Verify tightened mantis Head yaw +-35 is respected
  if (spec.species === 'ManteReligieuse') {
    const hl = table.limits.Head;
    assert.ok(Math.abs(hl.y[0] * RAD2DEG - (-35)) < 1e-9, 'Mantis Head yaw min should be -35');
    assert.ok(Math.abs(hl.y[1] * RAD2DEG - 35) < 1e-9, 'Mantis Head yaw max should be +35');
  }

  let maxOvershootDeg = 0;
  let totalTrials = 0;
  let totalClamped = 0;
  const SAMPLES_PER_BONE = 1000;

  for (const boneName of limitedBones) {
    const lim = table.limits[boneName];

    // Check rest pose is never clamped (for both identity and random restQ/frameQ)
    for (let r = 0; r < 5; r++) {
      const restQ = r === 0 ? { x: 0, y: 0, z: 0, w: 1 } : randomQuat(rng);
      const frameQ = r < 2 ? null : randomQuat(rng);
      const qRest = { ...restQ };
      const did = clampBoneLocalQuat(qRest, restQ, lim, frameQ);
      assert.equal(did, false, `${spec.species}.${boneName}: restQ should not be clamped`);
      const ov = measureLimitOvershoot(qRest, restQ, lim, frameQ);
      assert.ok(ov.maxOvershootDeg <= OVERSHOOT_TOL_DEG);
    }

    // Adversarial gimbal-lock & large-angle edge cases
    const edgeCases = [
      axisAngleQuat(1, 0, 0, Math.PI * 0.5),
      axisAngleQuat(1, 0, 0, -Math.PI * 0.5),
      axisAngleQuat(1, 0, 0, 150 * DEG2RAD),
      axisAngleQuat(1, 0, 0, -170 * DEG2RAD),
      axisAngleQuat(1, 0, 0, 120 * DEG2RAD),
      axisAngleQuat(0, 1, 0, Math.PI),
      axisAngleQuat(0, 0, 1, Math.PI),
      axisAngleQuat(0, 1, 0, -175 * DEG2RAD),
    ];

    for (let i = 0; i < SAMPLES_PER_BONE + edgeCases.length; i++) {
      const restQ = i % 3 === 0 ? { x: 0, y: 0, z: 0, w: 1 } : randomQuat(rng);
      const frameQ = i % 2 === 0 ? null : randomQuat(rng);
      const q = i < edgeCases.length
        ? qMul(restQ, edgeCases[i])
        : randomQuat(rng);

      const wasClamped = clampBoneLocalQuat(q, restQ, lim, frameQ);
      if (wasClamped) totalClamped++;
      totalTrials++;

      const ov = measureLimitOvershoot(q, restQ, lim, frameQ);
      if (ov.maxOvershootDeg > maxOvershootDeg) maxOvershootDeg = ov.maxOvershootDeg;
      assert.ok(
        ov.maxOvershootDeg <= OVERSHOOT_TOL_DEG,
        `${spec.species}.${boneName} trial ${i}: overshoot ${ov.maxOvershootDeg} deg > ${OVERSHOOT_TOL_DEG}`
      );

      // Idempotence: second clamp must be a no-op
      const secondClamp = clampBoneLocalQuat(q, restQ, lim, frameQ);
      assert.equal(
        secondClamp,
        false,
        `${spec.species}.${boneName} trial ${i}: clamp not idempotent`
      );
    }
  }

  // Test hierarchy-ordered enforceSkeletonLimits on a mock skeleton built from spec
  const boneMap = {};
  const infoMap = new Map();
  const visitOrder = [];

  for (const name of table.order) {
    const restQ = randomQuat(rng);
    const q = randomQuat(rng);
    const bone = {
      name,
      isBone: true,
      parent: null,
      quaternion: q,
      updateMatrixWorld() {
        visitOrder.push(name);
      },
    };
    boneMap[name] = bone;
    infoMap.set(bone, { restQ, frameQ: randomQuat(rng) });
  }
  for (const name of table.order) {
    const pName = table.parentOf[name];
    if (pName && boneMap[pName]) {
      boneMap[name].parent = boneMap[pName];
    }
  }

  const state = { clampedCount: 0, clampedNames: [] };
  const res = enforceSkeletonLimits(boneMap, table, infoMap, state);
  const firstEnforceCount = res.clampedCount;
  assert.equal(firstEnforceCount, getLastClampedCount());
  assert.equal(firstEnforceCount, res.clampedNames.length);
  assert.ok(firstEnforceCount > 0, `${spec.species}: random skeleton should have clamped bones`);

  // Verify strict parent-before-child ordering in table/state.order
  const posInOrder = new Map(state.order.map((n, idx) => [n, idx]));
  for (const name of state.order) {
    const p = boneMap[name].parent;
    if (p && posInOrder.has(p.name)) {
      assert.ok(
        posInOrder.get(p.name) < posInOrder.get(name),
        `${spec.species}: parent ${p.name} must precede child ${name}`
      );
    }
  }

  // Verify 0 overshoot on every bone after enforceSkeletonLimits
  let skelMaxOver = 0;
  for (const name of limitedBones) {
    const b = boneMap[name];
    const info = infoMap.get(b);
    const ov = measureLimitOvershoot(b.quaternion, info.restQ, table.limits[name], info.frameQ);
    if (ov.maxOvershootDeg > skelMaxOver) skelMaxOver = ov.maxOvershootDeg;
    assert.ok(ov.maxOvershootDeg <= OVERSHOOT_TOL_DEG);
  }

  // Verify second pass clamps 0 bones
  const res2 = enforceSkeletonLimits(boneMap, table, infoMap, state);
  assert.equal(res2.clampedCount, 0, `${spec.species}: second enforce pass should clamp 0 bones`);

  console.log(
    `PASS: ${spec.species} (${specFile}) | limited bones=${limitedBones.length}, ` +
    `trials=${totalTrials}, clamped=${totalClamped}, maxOvershoot=${maxOvershootDeg.toFixed(6)} deg, ` +
    `skeletonEnforce=${firstEnforceCount} clamped -> 2nd pass=${res2.clampedCount}, skelMaxOvershoot=${skelMaxOver.toFixed(6)} deg`
  );
}

testParsingAndMirroring();
const specFiles = fs.readdirSync(SPECS_DIR).filter((f) => f.endsWith('_spec.json')).sort();
assert.equal(specFiles.length, 3, `Expected 3 spec files in ${SPECS_DIR}, found ${specFiles.length}`);
specFiles.forEach((f, idx) => testSpec(f, 1337 + idx * 97));
console.log('ALL LIMIT TESTS PASSED (0.000000 deg overshoot across all 3 specs).');
