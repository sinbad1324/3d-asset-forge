/**
 * Allocation-light joint limit parsing, quaternion clamping, and
 * hierarchy-ordered skeleton limit enforcement for the Three.js insect viewer.
 *
 * Zero external dependencies: works both in Three.js (THREE.Quaternion / THREE.Bone)
 * and in standalone Node.js tests with plain { x, y, z, w } objects.
 *
 * Canonical joint frame convention (matches specs/*_spec.json):
 *   X = pitch / bend
 *   Y = yaw   / sweep
 *   Z = roll  / flap
 */

export const DEG2RAD = Math.PI / 180;
export const RAD2DEG = 180 / Math.PI;

const EPS = 1e-6;
const HALF_PI = Math.PI * 0.5;
const TWO_PI = Math.PI * 2;

// Module-level reusable scratch objects (zero per-call heap allocations in hot path)
const _qRestInv = { x: 0, y: 0, z: 0, w: 1 };
const _qDelta = { x: 0, y: 0, z: 0, w: 1 };
const _qDeltaF = { x: 0, y: 0, z: 0, w: 1 };
const _qFrameInv = { x: 0, y: 0, z: 0, w: 1 };
const _qTmp = { x: 0, y: 0, z: 0, w: 1 };
const _qTwist = { x: 0, y: 0, z: 0, w: 1 };
const _qTwistInv = { x: 0, y: 0, z: 0, w: 1 };
const _qSwing = { x: 0, y: 0, z: 0, w: 1 };
const _qClamped = { x: 0, y: 0, z: 0, w: 1 };
const _qOut = { x: 0, y: 0, z: 0, w: 1 };
const _eulerOut = { x: 0, y: 0, z: 0 };

// --- Low-level quaternion helpers (operate on any {x, y, z, w}) ---

function qMul(a, b, out) {
  const ax = a.x, ay = a.y, az = a.z, aw = a.w;
  const bx = b.x, by = b.y, bz = b.z, bw = b.w;
  out.x = aw * bx + ax * bw + ay * bz - az * by;
  out.y = aw * by - ax * bz + ay * bw + az * bx;
  out.z = aw * bz + ax * by - ay * bx + az * bw;
  out.w = aw * bw - ax * bx - ay * by - az * bz;
  return out;
}

function qInv(q, out) {
  const l2 = q.x * q.x + q.y * q.y + q.z * q.z + q.w * q.w;
  if (l2 < 1e-12) {
    out.x = 0; out.y = 0; out.z = 0; out.w = 1;
    return out;
  }
  const inv = 1 / l2;
  out.x = -q.x * inv;
  out.y = -q.y * inv;
  out.z = -q.z * inv;
  out.w = q.w * inv;
  return out;
}

function qNorm(q) {
  const len = Math.hypot(q.x, q.y, q.z, q.w);
  if (len < 1e-12) {
    q.x = 0; q.y = 0; q.z = 0; q.w = 1;
    return q;
  }
  const inv = 1 / len;
  q.x *= inv; q.y *= inv; q.z *= inv; q.w *= inv;
  return q;
}

function qCanonical(q) {
  qNorm(q);
  if (q.w < 0) {
    q.x = -q.x; q.y = -q.y; q.z = -q.z; q.w = -q.w;
  }
  return q;
}

function qWrite(target, src) {
  if (typeof target.set === 'function') {
    target.set(src.x, src.y, src.z, src.w);
  } else {
    target.x = src.x;
    target.y = src.y;
    target.z = src.z;
    target.w = src.w;
  }
}

function wrapPi(a) {
  return Math.atan2(Math.sin(a), Math.cos(a));
}

function clampVal(v, lo, hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

/**
 * Clamp an angle (in radians) into [lo, hi] using shortest distance on S^1.
 * Avoids 180-degree wrap jumps on wide asymmetric intervals such as [-5 deg, 135 deg].
 */
function clampAngleCircular(angle, lo, hi) {
  const a = wrapPi(angle);
  if (a >= lo && a <= hi) return a;
  if (a + TWO_PI >= lo && a + TWO_PI <= hi) return a + TWO_PI;
  if (a - TWO_PI >= lo && a - TWO_PI <= hi) return a - TWO_PI;
  const dLo = Math.abs(wrapPi(a - lo));
  const dHi = Math.abs(wrapPi(a - hi));
  return dLo <= dHi ? lo : hi;
}

/**
 * Extract intrinsic YXZ Euler angles (R = Ry(y) * Rx(x) * Rz(z)) from unit quaternion q.
 */
function quatToEulerYXZ(q, out) {
  const x = q.x, y = q.y, z = q.z, w = q.w;
  const m12 = 2 * (y * z - w * x);
  const clamped = clampVal(-m12, -1, 1);
  out.x = Math.asin(clamped);
  if (Math.abs(m12) < 0.9999999) {
    const m02 = 2 * (x * z + w * y);
    const m22 = 1 - 2 * (x * x + y * y);
    const m10 = 2 * (x * y + w * z);
    const m11 = 1 - 2 * (x * x + z * z);
    out.y = Math.atan2(m02, m22);
    out.z = Math.atan2(m10, m11);
  } else {
    const m20 = 2 * (x * z - w * y);
    const m00 = 1 - 2 * (y * y + z * z);
    out.y = Math.atan2(-m20, m00);
    out.z = 0;
  }
  return out;
}

/**
 * Compose unit quaternion from intrinsic YXZ Euler angles (q = qy * qx * qz).
 */
function eulerYXZToQuat(ex, ey, ez, out) {
  const c1 = Math.cos(ex * 0.5), s1 = Math.sin(ex * 0.5);
  const c2 = Math.cos(ey * 0.5), s2 = Math.sin(ey * 0.5);
  const c3 = Math.cos(ez * 0.5), s3 = Math.sin(ez * 0.5);
  out.x = s1 * c2 * c3 + c1 * s2 * s3;
  out.y = c1 * s2 * c3 - s1 * c2 * s3;
  out.z = c1 * c2 * s3 - s1 * s2 * c3;
  out.w = c1 * c2 * c3 + s1 * s2 * s3;
  return qNorm(out);
}

// --- Limit Parsing & L/R Mirroring ---

/**
 * Parse a single degree limit range into [minRad, maxRad].
 * Supports: [min, max], { min, max }, { lo, hi }, or a scalar symmetric limit.
 */
export function parseLimitRange(raw) {
  if (raw == null) return null;
  let lo, hi;
  if (Array.isArray(raw)) {
    if (raw.length < 2) return null;
    lo = Number(raw[0]);
    hi = Number(raw[1]);
  } else if (typeof raw === 'number') {
    if (!Number.isFinite(raw)) return null;
    lo = -Math.abs(raw);
    hi = Math.abs(raw);
  } else if (typeof raw === 'object') {
    lo = Number(raw.min ?? raw.lo ?? raw.low);
    hi = Number(raw.max ?? raw.hi ?? raw.high);
  } else {
    return null;
  }
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) return null;
  if (lo > hi) { const t = lo; lo = hi; hi = t; }
  return [lo * DEG2RAD, hi * DEG2RAD];
}

/**
 * Mirror parsed limits across the sagittal plane (Left <-> Right).
 * Pitch (X) is preserved; yaw/sweep (Y) and roll/flap (Z) are negated and swapped.
 */
export function mirrorLimits(limits) {
  if (!limits) return null;
  const x = limits.x ? [limits.x[0], limits.x[1]] : null;
  const y = limits.y ? [-limits.y[1], -limits.y[0]] : null;
  const z = limits.z ? [-limits.z[1], -limits.z[0]] : null;
  const activeAxes = [];
  if (x) activeAxes.push('x');
  if (y) activeAxes.push('y');
  if (z) activeAxes.push('z');
  return {
    x, y, z,
    activeAxes,
    isWing: !!limits.isWing,
  };
}

/**
 * Parse a bone's raw limits entry (object form or array form) into radians.
 * Object keys: pitch/x -> x, yaw/sweep/y -> y, roll/flap/z -> z.
 * Array form: [[pMin, pMax], [yMin, yMax], [rMin, rMax]] or [pMin, pMax].
 */
export function parseBoneLimits(rawLimits, isWing = false) {
  if (!rawLimits) return null;
  let x = null, y = null, z = null;
  let wingFlag = !!isWing;

  if (Array.isArray(rawLimits)) {
    if (rawLimits.length >= 2 && typeof rawLimits[0] === 'number' && typeof rawLimits[1] === 'number') {
      x = parseLimitRange(rawLimits);
    } else {
      x = parseLimitRange(rawLimits[0]);
      y = parseLimitRange(rawLimits[1]);
      z = parseLimitRange(rawLimits[2]);
    }
  } else if (typeof rawLimits === 'object') {
    if ('flap' in rawLimits || 'sweep' in rawLimits) wingFlag = true;
    x = parseLimitRange(rawLimits.pitch ?? rawLimits.x);
    y = parseLimitRange(rawLimits.yaw ?? rawLimits.sweep ?? rawLimits.y);
    z = parseLimitRange(rawLimits.roll ?? rawLimits.flap ?? rawLimits.z);
  } else {
    return null;
  }

  const activeAxes = [];
  if (x) activeAxes.push('x');
  if (y) activeAxes.push('y');
  if (z) activeAxes.push('z');
  if (activeAxes.length === 0) return null;

  return { x, y, z, activeAxes, isWing: wingFlag };
}

/**
 * Create a shifted copy of a parsed limit object (e.g. converting total knee flexion
 * limits into local delta limits around a flexed rest pose).
 */
export function shiftBoneLimits(limits, dx = 0, dy = 0, dz = 0) {
  if (!limits) return null;
  const x = limits.x ? [limits.x[0] + dx, limits.x[1] + dx] : null;
  const y = limits.y ? [limits.y[0] + dy, limits.y[1] + dy] : null;
  const z = limits.z ? [limits.z[0] + dz, limits.z[1] + dz] : null;
  return {
    x, y, z,
    activeAxes: limits.activeAxes.slice(),
    isWing: !!limits.isWing,
  };
}

function getLeftCounterpartName(name) {
  if (name.includes('_R_')) return name.replace('_R_', '_L_');
  if (name.endsWith('_R')) return name.slice(0, -2) + '_L';
  if (/^Leg_R\d/.test(name)) return name.replace(/^Leg_R/, 'Leg_L');
  return null;
}

/**
 * Parse all bone & leg limits from a species spec JSON.
 * Supports bones as array or object, legs.segments as array or object,
 * and automatic L -> R mirroring when R limits are not explicitly specified.
 *
 * Returns { limits: Record<string, BoneLimits>, order: string[], parentOf: Record<string, string|null> }.
 */
export function parseSpecLimits(spec) {
  const limits = Object.create(null);
  const parentOf = Object.create(null);
  const rawOrder = [];
  const seen = new Set();

  const registerBone = (name, parent) => {
    if (!name) return;
    if (!seen.has(name)) {
      seen.add(name);
      rawOrder.push(name);
    }
    if (parent !== undefined && parentOf[name] === undefined) {
      parentOf[name] = parent;
    }
  };

  // 1) Parse spec.bones (array or object form)
  const bonesSpec = spec?.bones;
  if (Array.isArray(bonesSpec)) {
    for (const b of bonesSpec) {
      if (!b || !b.name) continue;
      registerBone(b.name, b.parent ?? null);
      if (b.limits) {
        const parsed = parseBoneLimits(b.limits, b.name.startsWith('Wing_'));
        if (parsed) limits[b.name] = parsed;
      }
    }
  } else if (bonesSpec && typeof bonesSpec === 'object') {
    for (const [name, entry] of Object.entries(bonesSpec)) {
      if (name.startsWith('$')) continue;
      const isObjWithLimits = entry && typeof entry === 'object' && ('limits' in entry || 'parent' in entry);
      registerBone(name, isObjWithLimits ? (entry.parent ?? null) : null);
      const rawLim = isObjWithLimits ? entry.limits : entry;
      const parsed = parseBoneLimits(rawLim, name.startsWith('Wing_'));
      if (parsed) limits[name] = parsed;
    }
  }

  // 2) Parse spec.legs.segments (array or object form) across sides x indices
  const legsSpec = spec?.legs;
  if (legsSpec && legsSpec.segments) {
    const sides = Array.isArray(legsSpec.sides) ? legsSpec.sides : ['L', 'R'];
    const indices = Array.isArray(legsSpec.indices) ? legsSpec.indices : [1, 2, 3];
    const segList = Array.isArray(legsSpec.segments)
      ? legsSpec.segments
      : Object.entries(legsSpec.segments)
          .filter(([k]) => !k.startsWith('$'))
          .map(([name, val]) => (
            val && typeof val === 'object' && 'limits' in val
              ? { name, ...val }
              : { name, limits: val }
          ));

    for (const side of sides) {
      for (const idx of indices) {
        let prevParent = null;
        for (const seg of segList) {
          if (!seg || !seg.name) continue;
          const boneName = `Leg_${side}${idx}_${seg.name}`;
          const parentName = prevParent || seg.parent || 'Thorax';
          registerBone(boneName, parentName);
          if (!limits[boneName] && seg.limits) {
            const parsed = parseBoneLimits(seg.limits, false);
            if (parsed) {
              limits[boneName] = side === 'R' ? mirrorLimits(parsed) : parsed;
            }
          }
          prevParent = boneName;
        }
      }
    }
  }

  // 3) Auto-mirror L -> R for any R bone in the spec without explicit limits
  for (const name of rawOrder) {
    if (limits[name]) continue;
    const leftName = getLeftCounterpartName(name);
    if (leftName && limits[leftName]) {
      limits[name] = mirrorLimits(limits[leftName]);
    }
  }

  // 4) Topologically sort hierarchy order (parents strictly before children)
  const order = sortByParentMap(rawOrder, parentOf);
  return { limits, order, parentOf };
}

function sortByParentMap(names, parentOf) {
  const depthCache = new Map();
  const visiting = new Set();

  const getDepth = (name) => {
    if (depthCache.has(name)) return depthCache.get(name);
    if (visiting.has(name)) return 0; // cycle guard
    visiting.add(name);
    const p = parentOf[name];
    const d = p && p !== name && p in parentOf ? getDepth(p) + 1 : 0;
    visiting.delete(name);
    depthCache.set(name, d);
    return d;
  };

  const indexed = names.map((name, idx) => ({ name, depth: getDepth(name), idx }));
  indexed.sort((a, b) => (a.depth - b.depth) || (a.idx - b.idx));
  return indexed.map((item) => item.name);
}

// --- Delta Extraction & Overshoot Measurement ---

function computeDeltaInFrame(q, restQ, frameQ, outDeltaF) {
  qInv(restQ, _qRestInv);
  qMul(_qRestInv, q, _qDelta);
  qCanonical(_qDelta);
  if (frameQ) {
    qInv(frameQ, _qFrameInv);
    qMul(frameQ, _qDelta, _qTmp);
    qMul(_qTmp, _qFrameInv, outDeltaF);
    qCanonical(outDeltaF);
  } else {
    outDeltaF.x = _qDelta.x;
    outDeltaF.y = _qDelta.y;
    outDeltaF.z = _qDelta.z;
    outDeltaF.w = _qDelta.w;
  }
  return outDeltaF;
}

function extractTwistAngle(deltaF, axis) {
  const c = deltaF[axis];
  const w = deltaF.w;
  const len = Math.hypot(c, w);
  if (len < 1e-10) return 0;
  return wrapPi(2 * Math.atan2(c, w));
}

/**
 * Measure overshoot (radians and degrees) of local quaternion q relative to restQ
 * against parsed limits. Returns 0 when inside all limits.
 */
export function measureLimitOvershoot(q, restQ, limits, frameQ = null) {
  if (!limits || !limits.activeAxes || limits.activeAxes.length === 0) {
    return { maxOvershootRad: 0, maxOvershootDeg: 0, angles: { x: 0, y: 0, z: 0 } };
  }
  computeDeltaInFrame(q, restQ, frameQ, _qDeltaF);

  let maxOver = 0;
  let ax = 0, ay = 0, az = 0;

  if (limits.activeAxes.length === 1) {
    const axis = limits.activeAxes[0];
    const [lo, hi] = limits[axis];
    const theta = extractTwistAngle(_qDeltaF, axis);
    if (axis === 'x') ax = theta;
    else if (axis === 'y') ay = theta;
    else az = theta;

    const clamped = clampAngleCircular(theta, lo, hi);
    const over = Math.abs(wrapPi(theta - clamped));
    if (over > maxOver) maxOver = over;
  } else {
    quatToEulerYXZ(_qDeltaF, _eulerOut);
    ax = _eulerOut.x;
    ay = _eulerOut.y;
    az = _eulerOut.z;

    if (limits.x) {
      const [lo, hi] = limits.x;
      if (ax < lo) maxOver = Math.max(maxOver, lo - ax);
      else if (ax > hi) maxOver = Math.max(maxOver, ax - hi);
    }
    if (limits.y) {
      const [lo, hi] = limits.y;
      const cy = clampAngleCircular(ay, lo, hi);
      maxOver = Math.max(maxOver, Math.abs(wrapPi(ay - cy)));
    }
    if (limits.z) {
      const [lo, hi] = limits.z;
      const cz = clampAngleCircular(az, lo, hi);
      maxOver = Math.max(maxOver, Math.abs(wrapPi(az - cz)));
    }
  }

  return {
    maxOvershootRad: maxOver,
    maxOvershootDeg: maxOver * RAD2DEG,
    angles: { x: ax, y: ay, z: az },
  };
}

// --- Core Allocation-Light Quaternion Clamping ---

/**
 * Clamp bone local quaternion `q` in-place against `limits` relative to `restQ`.
 * Optional `frameQ` conjugates delta into the bone's canonical (X=pitch, Y=yaw, Z=roll) frame.
 *
 * - Single-axis limits use exact swing-twist decomposition (supports ranges > 90 deg, e.g. Tibia [-5, 135]).
 * - Multi-axis limits use intrinsic YXZ Euler decomposition with gimbal-lock handling.
 *
 * Returns true if `q` was clamped, false if already within limits.
 */
export function clampBoneLocalQuat(q, restQ, limits, frameQ = null) {
  if (!q || !restQ || !limits || !limits.activeAxes || limits.activeAxes.length === 0) {
    return false;
  }

  computeDeltaInFrame(q, restQ, frameQ, _qDeltaF);

  let clamped = false;

  if (limits.activeAxes.length === 1) {
    const axis = limits.activeAxes[0];
    const [lo, hi] = limits[axis];
    const c = _qDeltaF[axis];
    const w = _qDeltaF.w;
    const tLen = Math.hypot(c, w);

    if (tLen < 1e-7) {
      // Pure 180-deg orthogonal swing: twist is 0; if 0 is outside [lo, hi], snap to nearest bound
      if (0 < lo - EPS || 0 > hi + EPS) {
        const target = clampAngleCircular(0, lo, hi);
        const s = Math.sin(target * 0.5), co = Math.cos(target * 0.5);
        _qClamped.x = axis === 'x' ? s : 0;
        _qClamped.y = axis === 'y' ? s : 0;
        _qClamped.z = axis === 'z' ? s : 0;
        _qClamped.w = co;
        clamped = true;
      } else {
        return false;
      }
    } else {
      const invT = 1 / tLen;
      const tc = c * invT;
      const tw = w * invT;
      const theta = wrapPi(2 * Math.atan2(tc, tw));
      const cTheta = clampAngleCircular(theta, lo, hi);

      if (Math.abs(wrapPi(theta - cTheta)) <= EPS) {
        return false;
      }
      clamped = true;

      // Decompose deltaF = q_swing * q_twist  =>  q_swing = deltaF * q_twist^-1
      _qTwistInv.x = axis === 'x' ? -tc : 0;
      _qTwistInv.y = axis === 'y' ? -tc : 0;
      _qTwistInv.z = axis === 'z' ? -tc : 0;
      _qTwistInv.w = tw;
      qMul(_qDeltaF, _qTwistInv, _qSwing);
      // Enforce exact zero on twist component and non-negative w to avoid float drift
      _qSwing[axis] = 0;
      if (_qSwing.w < 0) {
        _qSwing.x = -_qSwing.x; _qSwing.y = -_qSwing.y; _qSwing.z = -_qSwing.z; _qSwing.w = -_qSwing.w;
      }
      qNorm(_qSwing);

      const s = Math.sin(cTheta * 0.5), co = Math.cos(cTheta * 0.5);
      _qTwist.x = axis === 'x' ? s : 0;
      _qTwist.y = axis === 'y' ? s : 0;
      _qTwist.z = axis === 'z' ? s : 0;
      _qTwist.w = co;

      qMul(_qSwing, _qTwist, _qClamped);
      qCanonical(_qClamped);
    }
  } else {
    // 2-axis or 3-axis limits: YXZ Euler decomposition
    quatToEulerYXZ(_qDeltaF, _eulerOut);
    const x = _eulerOut.x, y = _eulerOut.y, z = _eulerOut.z;

    let xc = x, yc = y, zc = z;
    if (limits.x) {
      // Keep X strictly away from ±pi/2 singularity if limits permit
      const loX = Math.max(-HALF_PI + 1e-5, limits.x[0]);
      const hiX = Math.min(HALF_PI - 1e-5, limits.x[1]);
      xc = clampVal(x, loX, hiX);
    }
    if (limits.y) yc = clampAngleCircular(y, limits.y[0], limits.y[1]);
    if (limits.z) zc = clampAngleCircular(z, limits.z[0], limits.z[1]);

    if (
      Math.abs(xc - x) <= EPS &&
      Math.abs(wrapPi(yc - y)) <= EPS &&
      Math.abs(wrapPi(zc - z)) <= EPS
    ) {
      return false;
    }
    clamped = true;
    eulerYXZToQuat(xc, yc, zc, _qClamped);
  }

  if (!clamped) return false;

  // Map clamped delta back from canonical frame into bone local space
  if (frameQ) {
    // _qFrameInv already holds frameQ^-1 from computeDeltaInFrame
    qMul(_qFrameInv, _qClamped, _qTmp);
    qMul(_qTmp, frameQ, _qDelta);
    qNorm(_qDelta);
  } else {
    _qDelta.x = _qClamped.x;
    _qDelta.y = _qClamped.y;
    _qDelta.z = _qClamped.z;
    _qDelta.w = _qClamped.w;
  }

  // q = restQ * delta
  qMul(restQ, _qDelta, _qOut);
  qNorm(_qOut);
  qWrite(q, _qOut);
  return true;
}

// --- Hierarchy-Ordered Skeleton Enforcement ---

/**
 * Build a hierarchy-ordered list of bone names (parents before children)
 * from a live boneMap (using bone.parent links when available, plus specOrder fallback).
 */
export function buildHierarchyOrder(boneMap, specOrder = null) {
  const names = Object.keys(boneMap);
  const nameSet = new Set(names);
  const parentOf = Object.create(null);

  for (const name of names) {
    const b = boneMap[name];
    const pName = b && b.parent && b.parent.isBone && nameSet.has(b.parent.name)
      ? b.parent.name
      : (b && typeof b.parentName === 'string' && nameSet.has(b.parentName) ? b.parentName : null);
    parentOf[name] = pName;
  }

  // Order list starting with specOrder (if supplied) so siblings stay in deterministic spec order
  const orderedInput = [];
  const added = new Set();
  if (Array.isArray(specOrder)) {
    for (const n of specOrder) {
      if (nameSet.has(n) && !added.has(n)) {
        orderedInput.push(n);
        added.add(n);
      }
    }
  }
  for (const n of names) {
    if (!added.has(n)) {
      orderedInput.push(n);
      added.add(n);
    }
  }
  return sortByParentMap(orderedInput, parentOf);
}

let _lastFrameClampedCount = 0;

export function getLastClampedCount() {
  return _lastFrameClampedCount;
}

/**
 * Enforce all spec joint limits across `boneMap` in strict hierarchy order (parent before child).
 *
 * @param {Record<string, any>} boneMap - map of boneName -> Bone (with .quaternion, optional .updateMatrixWorld)
 * @param {{ limits: Record<string, any>, order?: string[] }} limitTable - result of parseSpecLimits(spec)
 * @param {Map<any, any> | Record<string, any>} boneInfoMap - rest pose info ({ restQ, frameQ?, effectiveLimits? })
 * @param {{ clampedCount?: number, clampedNames?: string[], order?: string[] }} [state] - reusable per-frame state object
 * @returns {{ clampedCount: number, clampedNames: string[] }}
 */
export function enforceSkeletonLimits(boneMap, limitTable, boneInfoMap, state = null) {
  const out = state || { clampedCount: 0, clampedNames: [] };
  if (!out.clampedNames) out.clampedNames = [];
  out.clampedCount = 0;
  out.clampedNames.length = 0;

  if (!boneMap || !limitTable || !limitTable.limits) {
    _lastFrameClampedCount = 0;
    return out;
  }

  let order = out.order;
  if (!order || order.length === 0) {
    order = buildHierarchyOrder(boneMap, limitTable.order);
    if (state) state.order = order;
  }

  const isMap = boneInfoMap instanceof Map;

  for (let i = 0; i < order.length; i++) {
    const name = order[i];
    const bone = boneMap[name];
    if (!bone || !bone.quaternion) continue;

    const info = isMap ? boneInfoMap.get(bone) : (boneInfoMap ? boneInfoMap[name] : null);
    if (!info || !info.restQ) continue;

    const lim = info.effectiveLimits || limitTable.limits[name];
    if (!lim) continue;

    const didClamp = clampBoneLocalQuat(bone.quaternion, info.restQ, lim, info.frameQ || null);
    if (didClamp) {
      out.clampedCount++;
      out.clampedNames.push(name);
      if (typeof bone.updateMatrixWorld === 'function') {
        bone.updateMatrixWorld(true);
      }
    }
  }

  _lastFrameClampedCount = out.clampedCount;
  return out;
}
