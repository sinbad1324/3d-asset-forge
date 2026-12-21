import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import {
  parseSpecLimits,
  shiftBoneLimits,
  clampBoneLocalQuat,
  enforceSkeletonLimits,
} from './joint_limits.js';

const SPEC = window.__SPEC__ || {};
const GLB_B64 = window.__GLB_B64__ || '';
const LIMIT_TABLE = parseSpecLimits(SPEC);

const UP = new THREE.Vector3(0, 1, 0);
const FWD = new THREE.Vector3(0, 0, -1);
const EXPECTED_CORE = (SPEC.bones || []).map((b) => b.name);
const WALK_GROUPS = SPEC.gait?.groups || [];
const LEG_IDS = WALK_GROUPS.flat();                       // raptorial / tucked legs are not walked
const RAPTORIAL_IDS = new Set(SPEC.capabilities?.raptorialLegs || []);
const FLYER = !!SPEC.flight?.always;            // always airborne (dragonfly)
const WALKFLY = !!SPEC.flight && !SPEC.flight.always;   // walks, takes off with Space (mantis)
let flying = false;
const WING_BONES = (SPEC.bones || []).map((b) => b.name).filter((n) => n.startsWith('Wing_'));

// --- Scene, Renderer, Camera, Lights ---
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x23252a);
scene.fog = new THREE.Fog(0x23252a, 35, 95);

const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.02, 200);
camera.position.set(3.5, 2.4, 4.2);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.495;

scene.add(new THREE.HemisphereLight(0xeef2ff, 0x3b3e46, 0.9));
const keyLight = new THREE.DirectionalLight(0xfff7ee, 2.0);
keyLight.position.set(6, 10, 5);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.bias = -0.0005;
scene.add(keyLight, keyLight.target);

const rimLight = new THREE.DirectionalLight(0xaac4ff, 0.65);
rimLight.position.set(-7, 5, -6);
scene.add(rimLight);

// --- HUD ---
const hud = document.createElement('pre');
Object.assign(hud.style, {
  position: 'fixed', top: '10px', left: '10px', margin: '0', padding: '10px 12px',
  background: 'rgba(18,20,24,0.78)', color: '#e6e8ec', font: '12px/1.45 monospace',
  borderRadius: '6px', pointerEvents: 'none', border: '1px solid rgba(255,255,255,0.1)',
});
document.body.appendChild(hud);

// --- Reusable Scratch Math Objects (distinct per helper to prevent aliasing) ---
const _vAim = new THREE.Vector3(), _qAimP = new THREE.Quaternion(), _qAimT = new THREE.Quaternion(), _qAimD = new THREE.Quaternion();
const _vPose = new THREE.Vector3(), _qPose = new THREE.Quaternion();
const _vFoot = new THREE.Vector3(), _qFoot = new THREE.Quaternion();
const _vHip = new THREE.Vector3(), _vTibia = new THREE.Vector3(), _vAnkle = new THREE.Vector3();
const _vKnee = new THREE.Vector3(), _vE1 = new THREE.Vector3(), _vE2 = new THREE.Vector3();
const _vDir = new THREE.Vector3(), _vToT = new THREE.Vector3(), _qInvDelta = new THREE.Quaternion();
const _vA = new THREE.Vector3(), _vB = new THREE.Vector3(), _vC = new THREE.Vector3();
const _qA = new THREE.Quaternion(), _qB = new THREE.Quaternion(), _qYaw = new THREE.Quaternion(), _qTilt = new THREE.Quaternion();
const _eTilt = new THREE.Euler(0, 0, 0, 'YXZ');
const _qCanonDelta = new THREE.Quaternion(), _qCanonFrameInv = new THREE.Quaternion(), _qCanonTmp = new THREE.Quaternion();
const _eCanon = new THREE.Euler(0, 0, 0, 'YXZ');
const _qThoraxDelta = new THREE.Quaternion(), _vBodyUp = new THREE.Vector3();
const _qWindInv = new THREE.Quaternion(), _vWindBody = new THREE.Vector3();
const _vHead = new THREE.Vector3(), _vSegA = new THREE.Vector3(), _vSegB = new THREE.Vector3();
const _vClose = new THREE.Vector3(), _vPush = new THREE.Vector3(), _vOutward = new THREE.Vector3();
const _vPitchAxis = new THREE.Vector3(), _vTarsusRest = new THREE.Vector3(), _qTibiaW = new THREE.Quaternion();
const _ray = new THREE.Raycaster();
const _rayOrigin = new THREE.Vector3(), _rayDown = new THREE.Vector3(0, -1, 0);

// --- Helpers ---
const wrapAngle = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const clamp = THREE.MathUtils.clamp;
const degToRad = THREE.MathUtils.degToRad;
const expAlpha = (rate, dt) => 1 - Math.exp(-rate * dt);

function base64ToArrayBuffer(b64) {
  const bin = atob(b64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}

// --- Ground & Slope Test Geometry ---
let flatFloor, gridHelper, slopeMesh, groundTargets = [];

function buildGround(S) {
  const size = 60 * S;
  flatFloor = new THREE.Mesh(
    new THREE.PlaneGeometry(size, size),
    new THREE.MeshStandardMaterial({ color: 0x2c2f36, roughness: 0.92, metalness: 0.05 })
  );
  flatFloor.rotation.x = -Math.PI / 2;
  flatFloor.receiveShadow = true;
  scene.add(flatFloor);

  gridHelper = new THREE.GridHelper(size, 60, 0x565b66, 0x383c44);
  gridHelper.position.y = 0.002 * S;
  scene.add(gridHelper);

  // Sculpted ramp + smooth bumps for testing pitch/roll & foot IK
  const segs = 96;
  const sg = new THREE.PlaneGeometry(24 * S, 24 * S, segs, segs);
  sg.rotateX(-Math.PI / 2);
  const pos = sg.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    let y = 0;
    // Ramp along -Z (from z = -2.2S up to plateau at -6.5S, descending to -10.8S)
    const rx = Math.exp(-Math.pow(x / (2.8 * S), 4));
    const rz = clamp(1 - Math.abs(z + 6.5 * S) / (4.3 * S), 0, 1);
    const ramp = rz * rz * (3 - 2 * rz);
    y += 1.35 * S * rx * ramp;
    // Asymmetric bumps for combined pitch & roll
    const bumps = [
      [3.2 * S, -1.8 * S, 1.5 * S, 0.55 * S],
      [-3.0 * S, -2.5 * S, 1.7 * S, 0.65 * S],
      [2.2 * S, 2.8 * S, 1.6 * S, 0.50 * S],
      [-2.4 * S, 2.2 * S, 1.3 * S, 0.42 * S],
      [0.6 * S, -6.2 * S, 1.2 * S, 0.30 * S],
    ];
    for (const [bx, bz, rad, h] of bumps) {
      const d2 = (x - bx) * (x - bx) + (z - bz) * (z - bz);
      y += h * Math.exp(-d2 / (rad * rad));
    }
    pos.setY(i, y);
  }
  sg.computeVertexNormals();
  slopeMesh = new THREE.Mesh(
    sg,
    new THREE.MeshStandardMaterial({ color: 0x3b4048, roughness: 0.85, metalness: 0.05 })
  );
  slopeMesh.receiveShadow = true;
  slopeMesh.castShadow = true;
  slopeMesh.visible = false;
  scene.add(slopeMesh);
  groundTargets = [flatFloor];
}

function sampleGround(x, z, outPos, outNorm, S) {
  _rayOrigin.set(x, 20 * S, z);
  _ray.set(_rayOrigin, _rayDown);
  const hits = _ray.intersectObjects(groundTargets, false);
  if (hits.length > 0) {
    const h = hits[0];
    outPos.copy(h.point);
    if (outNorm) {
      outNorm.copy(h.face.normal).transformDirection(h.object.matrixWorld).normalize();
      if (outNorm.y < 0) outNorm.negate();
    }
  } else {
    outPos.set(x, 0, z);
    if (outNorm) outNorm.copy(UP);
  }
}

// --- Rig-Agnostic AIM Method & Bone Pose Helpers ---
const boneInfo = new Map();

function recordRestPose(root) {
  root.updateMatrixWorld(true);
  root.traverse((o) => {
    if (!o.isBone) return;
    const childBone = o.children.find((c) => c.isBone);
    const restQ = o.quaternion.clone();
    const restWorldQ = o.getWorldQuaternion(new THREE.Quaternion());
    const restWorldPos = o.getWorldPosition(new THREE.Vector3());
    let restDirLocal = null;
    if (childBone && childBone.position.lengthSq() > 1e-8) {
      restDirLocal = childBone.position.clone().normalize();
    }
    boneInfo.set(o, { restQ, restWorldQ, restWorldPos, restDirLocal, restDirBody: new THREE.Vector3() });
  });
  // Second pass (parent before child) fills leaf restDirLocal from parent & computes restDirBody
  root.traverse((o) => {
    if (!o.isBone) return;
    const info = boneInfo.get(o);
    if (!info.restDirLocal) {
      const pInfo = boneInfo.get(o.parent);
      info.restDirLocal = pInfo && pInfo.restDirLocal ? pInfo.restDirLocal.clone() : UP.clone();
    }
    info.restDirBody.copy(info.restDirLocal).applyQuaternion(info.restWorldQ).normalize();
  });
}

function setBoneWorldPose(bone, worldPos, worldQuat) {
  if (!bone || !bone.parent) return;
  bone.parent.updateMatrixWorld(true);
  if (worldPos) {
    _vPose.copy(worldPos);
    bone.parent.worldToLocal(_vPose);
    bone.position.copy(_vPose);
  }
  if (worldQuat) {
    bone.parent.getWorldQuaternion(_qPose);
    bone.quaternion.copy(_qPose.invert()).multiply(worldQuat);
  }
  bone.updateMatrixWorld(true);
}

function aimBone(bone, worldDir) {
  const info = boneInfo.get(bone);
  if (!info || !bone.parent || worldDir.lengthSq() < 1e-10) return;
  bone.parent.getWorldQuaternion(_qAimP);
  // Map desired world direction into parent frame, then into bone's rest local frame
  _vAim.copy(worldDir).normalize().applyQuaternion(_qAimP.invert());
  _vAim.applyQuaternion(_qAimT.copy(info.restQ).invert());
  _qAimD.setFromUnitVectors(info.restDirLocal, _vAim);
  bone.quaternion.copy(info.restQ).multiply(_qAimD);
  bone.updateMatrixWorld(true);
}

/**
 * Apply a YXZ Euler delta (pitch=x, yaw=y, roll=z) in the bone's canonical frame
 * relative to its rest local quaternion, keeping the bone in its parent's local space.
 */
function applyCanonicalDelta(bone, pitch, yaw, roll) {
  const info = boneInfo.get(bone);
  if (!info) return;
  _eCanon.set(pitch, yaw, roll, 'YXZ');
  _qCanonDelta.setFromEuler(_eCanon);
  if (info.frameQ) {
    _qCanonFrameInv.copy(info.frameQ).invert();
    _qCanonTmp.copy(_qCanonFrameInv).multiply(_qCanonDelta).multiply(info.frameQ);
    bone.quaternion.copy(info.restQ).multiply(_qCanonTmp);
  } else {
    bone.quaternion.copy(info.restQ).multiply(_qCanonDelta);
  }
  bone.updateMatrixWorld(true);
}

function clampBone(bone, countInSolver = true) {
  if (!bone) return false;
  const info = boneInfo.get(bone);
  if (!info) return false;
  const lim = info.effectiveLimits || LIMIT_TABLE.limits[bone.name];
  if (!lim) return false;
  const didClamp = clampBoneLocalQuat(bone.quaternion, info.restQ, lim, info.frameQ || null);
  if (didClamp) {
    if (countInSolver) frameSolverClamps++;
    bone.updateMatrixWorld(true);
  }
  return didClamp;
}

// --- State ---
const keys = {};
const bones = {};
const missingBones = [];
const legs = [];
const raptorialLegs = [];
const springs = [];
let prothoraxSpring = null;
const limitState = { clampedCount: 0, clampedNames: [], order: null };
let frameSolverClamps = 0, totalEnforceClamps = 0, peakEnforceClamps = 0;

let model = null, skelHelper = null;
let S = 1.0; // model units per stud
let restThoraxAboveGround = 0.5;
const thoraxHorizOffset = new THREE.Vector3();

const antPos = new THREE.Vector3();
const vel = new THREE.Vector3();
const prevThoraxVel = new THREE.Vector3();
const thoraxVel = new THREE.Vector3();
const prevThoraxPos = new THREE.Vector3();
const linAccBody = new THREE.Vector3();
const windWorld = new THREE.Vector3();

let antYaw = 0, angVel = 0, prevAngVel = 0, angAccYaw = 0;
let bodyPitch = 0, bodyRoll = 0, prevBodyPitch = 0, pitchVel = 0, prevPitchVel = 0, angAccPitch = 0;
let smoothBodyY = 0;
let gaitPhase = 0, swimPhase = 0, elapsed = 0;
let inAir = false, jumpY = 0, jumpVy = 0, landDip = 0, landDipVel = 0;
let coldMode = false, windMode = false, swimMode = false, slopeMode = false, showSkel = false;
let slipSmoothMm = 0, legFlipFrames = 0, fpsSmooth = 60;

// --- Input ---
window.addEventListener('keydown', (e) => {
  if (e.code === 'Tab' || e.code === 'Space') e.preventDefault();
  const first = !keys[e.code];
  keys[e.code] = true;
  if (!first || !model) return;
  if (e.code === 'Space' && WALKFLY && !swimMode && !flying) { flying = true; flyAlt = restThoraxAboveGround; flyVy = (SPEC.flight.takeoffSpeedStuds ?? 3) * S; }
  else if (e.code === 'Space' && !inAir && !swimMode && !FLYER && !WALKFLY) { inAir = true; jumpVy = 3.2 * S; }
  if (e.code === 'KeyR') coldMode = !coldMode;
  if (e.code === 'KeyF') windMode = !windMode;
  if (e.code === 'KeyT') {
    swimMode = !swimMode;
    if (!swimMode) regroundPlantedFeet();
  }
  if (e.code === 'KeyG') {
    slopeMode = !slopeMode;
    if (slopeMesh) slopeMesh.visible = slopeMode;
    groundTargets = slopeMode ? [slopeMesh, flatFloor] : [flatFloor];
    regroundPlantedFeet();
  }
  if (e.code === 'Tab') {
    showSkel = !showSkel;
    if (skelHelper) skelHelper.visible = showSkel;
  }
});
window.addEventListener('keyup', (e) => { keys[e.code] = false; });
window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// --- Spec Accessors ---
function getGaitSpec(running) {
  const g = (running ? SPEC.gait?.run : SPEC.gait?.walk) || SPEC.gait?.walk || {};
  return {
    cycleSeconds: g.cycleSeconds ?? (running ? 0.28 : 0.46),
    dutyFactor: clamp(g.dutyFactor ?? (running ? 0.54 : 0.62), 0.35, 0.85),
    stepLength: (g.stepLengthStuds ?? (running ? 1.25 : 0.9)) * S,
    liftHeight: (g.liftHeightStuds ?? (running ? 0.4 : 0.28)) * S,
    bodyHeight: (g.bodyHeightStuds != null ? g.bodyHeightStuds * S : restThoraxAboveGround),
  };
}

function getBodyBobAmp(running) {
  const b = SPEC.gait?.bodyBob;
  if (typeof b === 'number') return b * S;
  if (b && typeof b === 'object') {
    const v = (running ? (b.runStuds ?? b.amplitudeStuds) : (b.walkStuds ?? b.amplitudeStuds)) ?? b.heightStuds ?? 0.05;
    return v * S;
  }
  return (running ? 0.07 : 0.04) * S;
}

function parseFootOffset(raw, fallback) {
  if (Array.isArray(raw)) {
    return raw.length === 2 ? new THREE.Vector3(raw[0] * S, 0, raw[1] * S) : new THREE.Vector3(raw[0] * S, 0, raw[2] * S);
  }
  if (raw && typeof raw === 'object' && 'x' in raw) {
    return new THREE.Vector3((raw.x || 0) * S, 0, (raw.z || 0) * S);
  }
  return fallback.clone();
}

function getFootTipWorldPos(leg, out) {
  if (leg.tip) return leg.tip.getWorldPosition(out);
  leg.tarsus.getWorldPosition(out);
  leg.tarsus.getWorldQuaternion(_qFoot);
  const tInfo = boneInfo.get(leg.tarsus);
  _vFoot.copy(tInfo.restDirLocal).applyQuaternion(_qFoot).normalize();
  return out.addScaledVector(_vFoot, leg.tarsusLen);
}

function regroundPlantedFeet() {
  for (const leg of legs) {
    if (!leg.swinging) {
      sampleGround(leg.plantedPos.x, leg.plantedPos.z, leg.plantedPos, leg.plantedNormal, S);
      leg.targetPos.copy(leg.plantedPos);
    }
  }
}

// --- Load Model ---
function initRig(gltf) {
  model = gltf.scene;
  scene.add(model);
  model.traverse((o) => {
    if (o.isBone) bones[o.name] = o;
    if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.frustumCulled = false; }
  });
  recordRestPose(model);

  // Check expected bones
  for (const name of EXPECTED_CORE) if (!bones[name]) missingBones.push(name);

  // Measure body length -> scale S
  model.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(model);
  const size = box.getSize(new THREE.Vector3());
  const measuredLen = size.z > 1e-4 ? size.z : Math.max(size.x, size.y, 1);
  S = measuredLen / (SPEC.bodyLengthStuds || 3.0);

  buildGround(S);

  // Rest root & thorax offsets
  const rootInfo = boneInfo.get(bones.HumanoidRootPart);
  const thxInfo = boneInfo.get(bones.Thorax);
  const rootRestPos = rootInfo ? rootInfo.restWorldPos : new THREE.Vector3();
  const thxRestPos = thxInfo ? thxInfo.restWorldPos : new THREE.Vector3(0, size.y * 0.5, 0);
  thoraxHorizOffset.set(thxRestPos.x - rootRestPos.x, 0, thxRestPos.z - rootRestPos.z);

  // Tripod groups
  const groups = WALK_GROUPS;
  const groupOf = (id) => (groups[0].includes(id) ? 0 : 1);
  const specOffsets = SPEC.legs?.restFootOffsetStuds || {};

  // Initialize canonical joint frames & effective limits for all bones
  for (const [b, info] of boneInfo.entries()) {
    info.frameQ = info.restWorldQ.clone();
    info.effectiveLimits = LIMIT_TABLE.limits[b.name] || null;
  }

  // Build anatomical leg frames (X=pitch, Y=yaw=UP, Z=-legOut; Tibia flipped so +pitch=flexion)
  // for ALL legs (walking, raptorial, and tucked)
  const allLegSides = SPEC.legs?.sides || ['L', 'R'];
  const allLegIndices = SPEC.legs?.indices || [1, 2, 3];
  const walkLegSet = new Set(LEG_IDS);
  for (const side of allLegSides) {
    for (const idx of allLegIndices) {
      const id = `Leg_${side}${idx}`;
      const coxa = bones[`${id}_Coxa`], femur = bones[`${id}_Femur`];
      const tibia = bones[`${id}_Tibia`], tarsus = bones[`${id}_Tarsus`];
      if (!coxa || !femur || !tibia || !tarsus) continue;

      const pC = boneInfo.get(coxa).restWorldPos;
      const pF = boneInfo.get(femur).restWorldPos;
      const pTi = boneInfo.get(tibia).restWorldPos;
      const pTa = boneInfo.get(tarsus).restWorldPos;

      const legOut = new THREE.Vector3(pTi.x - pF.x, 0, pTi.z - pF.z);
      if (legOut.lengthSq() < 1e-6) legOut.set(pTa.x - pC.x, 0, pTa.z - pC.z);
      if (legOut.lengthSq() < 1e-6) legOut.set(side === 'L' ? 1 : -1, 0, 0);
      legOut.normalize();

      const legZ = legOut.clone().negate();
      const legX = new THREE.Vector3().crossVectors(UP, legZ).normalize();
      const legFrameInv = new THREE.Quaternion().setFromRotationMatrix(
        new THREE.Matrix4().makeBasis(legX, UP, legZ)
      ).invert();

      for (const segBone of [coxa, femur, tarsus]) {
        const si = boneInfo.get(segBone);
        si.frameQ = legFrameInv.clone().multiply(si.restWorldQ);
      }

      // Tibia: flipped hinge (-legX, -UP, legZ) so +pitch = knee flexion, shifted by -restFlex
      const negLegX = legX.clone().negate();
      const tibFrameInv = new THREE.Quaternion().setFromRotationMatrix(
        new THREE.Matrix4().makeBasis(negLegX, UP.clone().negate(), legZ)
      ).invert();
      const tiInfo = boneInfo.get(tibia);
      tiInfo.frameQ = tibFrameInv.multiply(tiInfo.restWorldQ);
      const fDir = pTi.clone().sub(pF).normalize();
      const tDir = pTa.clone().sub(pTi).normalize();
      let restFlex = Math.acos(clamp(fDir.dot(tDir), -1, 1));
      if (new THREE.Vector3().crossVectors(fDir, tDir).dot(negLegX) < 0) restFlex = -restFlex;
      tiInfo.restFlex = restFlex;
      const rawTibLim = LIMIT_TABLE.limits[tibia.name];
      if (rawTibLim) {
        tiInfo.effectiveLimits = shiftBoneLimits(rawTibLim, -restFlex, 0, 0);
      }

      // Register non-walking raptorial legs (held in clamped prayer pose + head keep-out)
      if (!walkLegSet.has(id) && (RAPTORIAL_IDS.has(id) || (SPEC.headClearanceRadiusStuds > 0 && idx === 1))) {
        const tip = bones[`${id}_Tip`] || tarsus.children.find((c) => c.isBone) || null;
        const tibiaLen = Math.max(1e-4, pTi.distanceTo(pTa));
        const tarsusLen = tip ? Math.max(1e-4, pTa.distanceTo(boneInfo.get(tip).restWorldPos)) : tibiaLen * 0.4;
        const sideSign = Math.sign(pC.x - thxRestPos.x) || (side === 'L' ? 1 : -1);
        raptorialLegs.push({
          id, sideSign, coxa, femur, tibia, tarsus, tip, tarsusLen,
        });
      }
    }
  }

  // Build walking legs
  let footYSum = 0;
  const dotGeo = new THREE.SphereGeometry(0.055 * S, 10, 10);
  for (let i = 0; i < LEG_IDS.length; i++) {
    const id = LEG_IDS[i];
    const coxa = bones[`${id}_Coxa`], femur = bones[`${id}_Femur`];
    const tibia = bones[`${id}_Tibia`], tarsus = bones[`${id}_Tarsus`];
    if (!coxa || !femur || !tibia || !tarsus) continue;
    const tip = bones[`${id}_Tip`] || tarsus.children.find((c) => c.isBone) || null;

    const pC = boneInfo.get(coxa).restWorldPos;
    const pF = boneInfo.get(femur).restWorldPos;
    const pTi = boneInfo.get(tibia).restWorldPos;
    const pTa = boneInfo.get(tarsus).restWorldPos;
    const femurLen = Math.max(1e-4, pF.distanceTo(pTi));
    const tibiaLen = Math.max(1e-4, pTi.distanceTo(pTa));
    const tarsusLen = tip ? Math.max(1e-4, pTa.distanceTo(boneInfo.get(tip).restWorldPos)) : tibiaLen * 0.5;

    const leg = {
      id, index: i, group: groupOf(id), side: id.includes('_L') ? -1 : 1,
      coxa, femur, tibia, tarsus, tip, femurLen, tibiaLen, tarsusLen,
      coxaRestDirBody: pF.distanceTo(pC) > 1e-5 ? pF.clone().sub(pC).normalize() : boneInfo.get(coxa).restDirBody.clone(),
      coxaRestYaw: 0, restOffset: new THREE.Vector3(),
      plantedPos: new THREE.Vector3(), plantedNormal: UP.clone(),
      targetPos: new THREE.Vector3(), targetNormal: UP.clone(),
      swinging: false, swingT: 0, swingDur: 0.2,
      swingStart: new THREE.Vector3(), swingEnd: new THREE.Vector3(), swingEndNormal: UP.clone(),
      prevActualFoot: new THREE.Vector3(), wasPlanted: false,
      dot: new THREE.Mesh(dotGeo, new THREE.MeshBasicMaterial({ color: 0x33ee66 })),
    };

    const restTip = getFootTipWorldPos(leg, new THREE.Vector3());
    footYSum += restTip.y;
    const measuredOff = new THREE.Vector3(restTip.x - rootRestPos.x, 0, restTip.z - rootRestPos.z);
    leg.restOffset.copy(parseFootOffset(specOffsets[id] ?? specOffsets[id.replace('Leg_', '')], measuredOff));
    const refH = Math.hypot(leg.coxaRestDirBody.x, leg.coxaRestDirBody.z) > 0.1 ? leg.coxaRestDirBody : leg.restOffset;
    leg.coxaRestYaw = Math.atan2(refH.x, refH.z);

    sampleGround(leg.restOffset.x, leg.restOffset.z, leg.plantedPos, leg.plantedNormal, S);
    leg.targetPos.copy(leg.plantedPos);
    leg.targetNormal.copy(leg.plantedNormal);
    leg.prevActualFoot.copy(leg.plantedPos);
    scene.add(leg.dot);
    legs.push(leg);
  }

  const avgRestFootY = legs.length ? footYSum / legs.length : box.min.y;
  restThoraxAboveGround = Math.max(0.1 * S, thxRestPos.y - avgRestFootY);
  smoothBodyY = getGaitSpec(false).bodyHeight;

  // Build secondary-motion springs (ordered parent before child, clamped to spec limits)
  const makeSpring = (name) => {
    const bone = bones[name];
    if (!bone) return null;
    const sp = SPEC.springs?.[name] || {};
    const isAnt = name.startsWith('Antenna');
    const isMandible = name.startsWith('Mandible');
    const isProthorax = name === 'Prothorax';
    const isTip = /_(2|3|4|5)$/.test(name);
    const k = sp.stiffness ?? (isAnt ? (isTip ? 28 : 42) : (isTip ? 22 : 32));
    const rawD = sp.damping ?? (isAnt ? 0.45 : 0.55);
    const c = rawD <= 1.5 ? 2 * rawD * Math.sqrt(k) : rawD;
    const lim = LIMIT_TABLE.limits[name];
    const minX = lim?.x ? lim.x[0] : (isMandible ? 0 : -0.65);
    const maxX = lim?.x ? lim.x[1] : (isMandible ? 0 : 0.65);
    const minY = lim?.y ? lim.y[0] : -0.65;
    const maxY = lim?.y ? lim.y[1] : 0.65;
    return {
      name, bone, isAnt, isMandible, isProthorax, isTip,
      side: (name.includes('_L_') || name.endsWith('_L')) ? 1 : -1,
      k, c, windSus: sp.windSusceptibility ?? (isAnt ? (isTip ? 1.2 : 0.85) : 0.3),
      minX, maxX, minY, maxY,
      ax: 0, ay: 0, vx: 0, vy: 0,
    };
  };

  const springNames = Object.keys(SPEC.springs || {}).filter((n) => /^(Antenna|Abdomen|Prothorax|Mandible)/.test(n));
  // Sort springs in hierarchy order so parent springs always update before children
  const specOrderIdx = new Map(LIMIT_TABLE.order.map((n, idx) => [n, idx]));
  springNames.sort((a, b) => (specOrderIdx.get(a) ?? 999) - (specOrderIdx.get(b) ?? 999));
  for (const name of springNames) {
    const entry = makeSpring(name);
    if (!entry) continue;
    if (entry.isProthorax) prothoraxSpring = entry;
    else springs.push(entry);
  }

  // Skeleton helper (toggled with Tab)
  skelHelper = new THREE.SkeletonHelper(model);
  skelHelper.visible = false;
  scene.add(skelHelper);

  // Frame camera nicely to model scale
  const camDist = 2.6 * measuredLen;
  camera.position.set(camDist * 0.72, camDist * 0.52, camDist * 0.85);
  controls.target.set(0, smoothBodyY, 0);
  controls.update();
  keyLight.shadow.camera.left = -6 * S; keyLight.shadow.camera.right = 6 * S;
  keyLight.shadow.camera.top = 6 * S; keyLight.shadow.camera.bottom = -6 * S;
  keyLight.shadow.camera.near = 0.5 * S; keyLight.shadow.camera.far = 28 * S;
  keyLight.shadow.camera.updateProjectionMatrix();
  prevThoraxPos.set(0, smoothBodyY, 0);
}

// --- Plane Fit to Foot Contacts (2x2 OLS in yaw frame) ---
function fitGroundPlane(yaw) {
  if (legs.length === 0) return { avgY: 0, pitch: 0, roll: 0 };
  let cx = 0, cy = 0, cz = 0;
  const pts = [];
  for (const leg of legs) {
    const p = leg.swinging ? leg.swingEnd : leg.plantedPos;
    pts.push(p);
    cx += p.x; cy += p.y; cz += p.z;
  }
  const n = pts.length;
  cx /= n; cy /= n; cz /= n;
  if (n < 3) return { avgY: cy, pitch: 0, roll: 0 };

  const cosY = Math.cos(-yaw), sinY = Math.sin(-yaw);
  let suu = 0, svv = 0, suv = 0, suh = 0, svh = 0;
  for (const p of pts) {
    const dx = p.x - cx, dy = p.y - cy, dz = p.z - cz;
    const u = dx * cosY + dz * sinY;       // body +right
    const v = -(-dx * sinY + dz * cosY);   // body +forward (-Z)
    suu += u * u; svv += v * v; suv += u * v; suh += u * dy; svh += v * dy;
  }
  const det = suu * svv - suv * suv;
  if (Math.abs(det) < 1e-8) return { avgY: cy, pitch: 0, roll: 0 };
  const a = (svv * suh - suv * svh) / det; // dy / d(right)
  const b = (suu * svh - suv * suh) / det; // dy / d(forward)
  return { avgY: cy, pitch: Math.atan(b), roll: Math.atan(a) };
}

// --- Analytic 2-Link + Coxa Leg IK (AIM Method, Dorsal Pole, Spec-Clamped) ---
function solveLegIK(leg, thoraxDeltaQ, bodyUp) {
  _qInvDelta.copy(thoraxDeltaQ).invert();
  const coxaLim = LIMIT_TABLE.limits[leg.coxa.name];
  const yawMin = coxaLim?.y ? coxaLim.y[0] : -degToRad(35);
  const yawMax = coxaLim?.y ? coxaLim.y[1] : degToRad(35);
  const pitchMin = coxaLim?.x ? coxaLim.x[0] : -degToRad(25);
  const pitchMax = coxaLim?.x ? coxaLim.x[1] : degToRad(30);

  // 1) Coxa yaws and pitches gently toward foot target in body frame (clamped to Coxa limits)
  leg.coxa.getWorldPosition(_vHip);
  _vToT.copy(leg.targetPos).sub(_vHip).applyQuaternion(_qInvDelta);
  const dYaw = clamp(wrapAngle(Math.atan2(_vToT.x, _vToT.z) - leg.coxaRestYaw), yawMin, yawMax);
  const targetLen = _vToT.length();
  const restElev = Math.asin(clamp(leg.coxaRestDirBody.y, -1, 1));
  const targElev = targetLen > 1e-5 ? Math.asin(clamp(_vToT.y / targetLen, -1, 1)) : restElev;
  const dPitch = clamp((targElev - restElev) * 0.3, pitchMin, pitchMax);

  _vPitchAxis.crossVectors(UP, _vDir.copy(leg.coxaRestDirBody).negate());
  if (_vPitchAxis.lengthSq() > 1e-6) {
    _vPitchAxis.normalize();
    _vDir.copy(leg.coxaRestDirBody).applyAxisAngle(_vPitchAxis, dPitch);
  } else {
    _vDir.copy(leg.coxaRestDirBody);
  }
  _vDir.applyAxisAngle(UP, dYaw).applyQuaternion(thoraxDeltaQ);
  aimBone(leg.coxa, _vDir);
  clampBone(leg.coxa);

  // 2) Ankle target = foot tip backed up along ground normal by tarsusLen
  const tarsusDir = _vA.copy(leg.targetNormal).negate().normalize();
  _vAnkle.copy(leg.targetPos).addScaledVector(tarsusDir, -leg.tarsusLen);

  // 3) Analytic 2-link femur+tibia via law of cosines with dorsal pole = bodyUp,
  //    clamping reach distance d so knee flexion stays inside Tibia limits
  leg.femur.getWorldPosition(_vHip);
  _vToT.copy(_vAnkle).sub(_vHip);
  const dist = _vToT.length();
  const L1 = leg.femurLen, L2 = leg.tibiaLen;
  const tibiaRawLim = LIMIT_TABLE.limits[leg.tibia.name];
  const minFlex = Math.max(0.02, tibiaRawLim?.x ? tibiaRawLim.x[0] : 0.02);
  const maxFlex = Math.min(Math.PI - 0.05, tibiaRawLim?.x ? tibiaRawLim.x[1] : degToRad(135));
  const dMinFlex = Math.sqrt(Math.max(1e-8, L1 * L1 + L2 * L2 + 2 * L1 * L2 * Math.cos(maxFlex)));
  const dMaxFlex = Math.sqrt(Math.max(1e-8, L1 * L1 + L2 * L2 + 2 * L1 * L2 * Math.cos(minFlex)));
  const dLo = Math.max(Math.abs(L1 - L2) + 1e-4, dMinFlex);
  const dHi = Math.min((L1 + L2) * 0.999, dMaxFlex);
  const d = clamp(dist, dLo, Math.max(dLo, dHi));

  if (dist > 1e-5) _vE1.copy(_vToT).multiplyScalar(1 / dist);
  else _vE1.copy(_vDir).normalize();

  _vE2.copy(bodyUp).addScaledVector(_vE1, -bodyUp.dot(_vE1));
  if (_vE2.lengthSq() < 1e-6) _vE2.copy(_vDir).addScaledVector(_vE1, -_vDir.dot(_vE1));
  _vE2.normalize();

  const cosA = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
  const sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));
  _vKnee.copy(_vHip).addScaledVector(_vE1, L1 * cosA).addScaledVector(_vE2, L1 * sinA);

  // Aim Femur and clamp swing within Femur limits before reading actual knee position
  aimBone(leg.femur, _vDir.copy(_vKnee).sub(_vHip));
  clampBone(leg.femur);

  // Aim Tibia from actual clamped knee and clamp within Tibia flexion limits
  leg.tibia.getWorldPosition(_vTibia);
  _vAnkle.copy(_vHip).addScaledVector(_vE1, d);
  aimBone(leg.tibia, _vDir.copy(_vAnkle).sub(_vTibia));
  clampBone(leg.tibia);

  // Blend Tarsus from rest continuation toward ground normal within ankle limits
  const tarsusInfo = boneInfo.get(leg.tarsus);
  const tarsusLim = LIMIT_TABLE.limits[leg.tarsus.name];
  const maxAnkle = tarsusLim?.x ? Math.min(Math.abs(tarsusLim.x[0]), Math.abs(tarsusLim.x[1])) : degToRad(45);
  leg.tibia.getWorldQuaternion(_qTibiaW);
  _qTibiaW.multiply(tarsusInfo.restQ);
  _vTarsusRest.copy(tarsusInfo.restDirLocal).applyQuaternion(_qTibiaW).normalize();
  const ankleAng = Math.acos(clamp(_vTarsusRest.dot(tarsusDir), -1, 1));
  const blend = ankleAng > 1e-5 ? Math.min(0.85, maxAnkle / ankleAng) : 0;
  _vDir.copy(_vTarsusRest).lerp(tarsusDir, blend).normalize();
  aimBone(leg.tarsus, _vDir);
  clampBone(leg.tarsus);

  // Check for pole flip on actual solved skeleton (knee below hip-foot line)
  const actualFoot = getFootTipWorldPos(leg, _vB);
  _vToT.copy(actualFoot).sub(_vHip);
  const hfLen = _vToT.length();
  let flipped = false;
  if (hfLen > 1e-5) {
    _vToT.multiplyScalar(1 / hfLen);
    _vDir.copy(_vTibia).sub(_vHip);
    _vDir.addScaledVector(_vToT, -_vDir.dot(_vToT));
    if (_vDir.dot(bodyUp) < -1e-3 * S) flipped = true;
  }
  return { flipped, actualFoot };
}

// --- Step a single canonical spring clamped to its spec limits ---
function stepSpring(sp, tx, ty, fx, fy, subSteps, h) {
  for (let s = 0; s < subSteps; s++) {
    sp.vx += (sp.k * (tx - sp.ax) - sp.c * sp.vx + fx) * h;
    sp.vy += (sp.k * (ty - sp.ay) - sp.c * sp.vy + fy) * h;
    let nextX = sp.ax + sp.vx * h;
    let nextY = sp.ay + sp.vy * h;
    if (nextX < sp.minX) { nextX = sp.minX; if (sp.vx < 0) sp.vx = 0; }
    else if (nextX > sp.maxX) { nextX = sp.maxX; if (sp.vx > 0) sp.vx = 0; }
    if (nextY < sp.minY) { nextY = sp.minY; if (sp.vy < 0) sp.vy = 0; }
    else if (nextY > sp.maxY) { nextY = sp.maxY; if (sp.vy > 0) sp.vy = 0; }
    sp.ax = nextX;
    sp.ay = nextY;
  }
}

// --- Hierarchy-Ordered Prothorax -> Head Pose ---
function updateProthoraxAndHead(dt, thoraxDeltaQ, idleBlend, headPitch, headYaw, headRoll) {
  const windBody = _vWindBody.copy(windWorld).applyQuaternion(_qWindInv.copy(thoraxDeltaQ).invert());
  const subSteps = Math.max(1, Math.ceil(dt / 0.008));
  const h = dt / subSteps;

  // 1) Pose & clamp Prothorax first so Head and raptorial forelegs inherit its pose
  if (bones.Prothorax) {
    if (prothoraxSpring) {
      const sp = prothoraxSpring;
      const info = boneInfo.get(sp.bone);
      _vB.copy(linAccBody).multiplyScalar(-0.18 / S).addScaledVector(windBody, sp.windSus);
      _vC.crossVectors(info.restDirBody, _vB);
      const fx = _vC.x - angAccPitch * 0.14;
      const fy = _vC.y - angAccYaw * 0.16;
      const tx = idleBlend * degToRad(2.0) * Math.sin(elapsed * 0.6);
      const ty = idleBlend * degToRad(4.0) * Math.sin(elapsed * 0.3 * Math.PI * 2);
      stepSpring(sp, tx, ty, fx, fy, subSteps, h);
      applyCanonicalDelta(bones.Prothorax, sp.ax, sp.ay, 0);
    }
    clampBone(bones.Prothorax);
    bones.Prothorax.updateMatrixWorld(true);
  }

  // 2) Pose & clamp Head in its parent's local space (follows Prothorax -> Thorax -> Root)
  if (bones.Head) {
    const hLim = LIMIT_TABLE.limits.Head;
    const p = hLim?.x ? clamp(headPitch, hLim.x[0], hLim.x[1]) : headPitch;
    const y = hLim?.y ? clamp(headYaw, hLim.y[0], hLim.y[1]) : headYaw;
    const r = hLim?.z ? clamp(headRoll, hLim.z[0], hLim.z[1]) : headRoll;
    applyCanonicalDelta(bones.Head, p, y, r);
    clampBone(bones.Head);
    bones.Head.updateMatrixWorld(true);
  }
}

// --- Closest Point on Segment [a, b] to Point p ---
function closestPointOnSegment(a, b, p, out) {
  _vDir.copy(b).sub(a);
  const lenSq = _vDir.lengthSq();
  if (lenSq < 1e-10) return out.copy(a);
  const t = clamp(out.copy(p).sub(a).dot(_vDir) / lenSq, 0, 1);
  return out.copy(a).addScaledVector(_vDir, t);
}

// --- Raptorial Forelegs: Clamped Prayer Pose + Head Keep-Out Sphere ---
function updateRaptorialLegs(thoraxDeltaQ, idleBlend) {
  if (raptorialLegs.length === 0) return;

  const hasClearance = !!(SPEC.headClearanceRadiusStuds > 0 && bones.Head);
  const clearanceR = hasClearance ? SPEC.headClearanceRadiusStuds * S : 0;
  if (hasClearance) bones.Head.getWorldPosition(_vHead);

  for (const rleg of raptorialLegs) {
    // 1) Hold in gentle clamped prayer pose relative to rest pose
    const ph = elapsed * 1.4 + (rleg.sideSign > 0 ? 0 : 0.45);
    const amp = 0.35 + 0.65 * idleBlend;
    applyCanonicalDelta(rleg.coxa, degToRad(2.5) * Math.sin(ph) * amp, rleg.sideSign * degToRad(2.0) * Math.cos(ph * 0.8) * amp, 0);
    clampBone(rleg.coxa);
    applyCanonicalDelta(rleg.femur, degToRad(3.5) * Math.sin(ph + 0.5) * amp, 0, 0);
    clampBone(rleg.femur);
    applyCanonicalDelta(rleg.tibia, 0, 0, 0);
    clampBone(rleg.tibia);
    applyCanonicalDelta(rleg.tarsus, degToRad(2.0) * Math.sin(ph + 1.0) * idleBlend, 0, 0);
    clampBone(rleg.tarsus);

    // 2) Push femur / tibia / tarsus out of the Head keep-out sphere before final clamp
    if (hasClearance) {
      _vOutward.set(rleg.sideSign * 0.72, -0.64, -0.26).normalize().applyQuaternion(thoraxDeltaQ);
      const chain = [
        { bone: rleg.femur, next: rleg.tibia },
        { bone: rleg.tibia, next: rleg.tarsus },
        { bone: rleg.tarsus, next: null },
      ];
      for (const link of chain) {
        link.bone.getWorldPosition(_vSegA);
        if (link.next) link.next.getWorldPosition(_vSegB);
        else getFootTipWorldPos(rleg, _vSegB);

        closestPointOnSegment(_vSegA, _vSegB, _vHead, _vClose);
        const distClose = _vClose.distanceTo(_vHead);
        const distEnd = _vSegB.distanceTo(_vHead);
        if (distClose < clearanceR || distEnd < clearanceR) {
          const intrudePt = distEnd <= distClose ? _vSegB : _vClose;
          _vPush.copy(intrudePt).sub(_vHead);
          if (_vPush.lengthSq() < 1e-8) _vPush.copy(_vOutward);
          else _vPush.normalize();
          if (_vPush.dot(_vOutward) < 0.2) {
            _vPush.lerp(_vOutward, 0.5).normalize();
          }
          // Push target point just outside the keep-out sphere and aim segment away from head
          _vClose.copy(_vHead).addScaledVector(_vPush, clearanceR + 0.03 * S);
          _vDir.copy(_vClose).sub(_vSegA);
          if (_vDir.lengthSq() > 1e-8) {
            aimBone(link.bone, _vDir);
          }
        }
      }
    }
  }
}

// --- Secondary Motion: Sub-Stepped Semi-Implicit Springs (Spec-Clamped, Parent-Relative) ---
function updateSecondaryMotion(dt, thoraxDeltaQ, bodyUp, idleBlend) {
  const windBody = _vWindBody.copy(windWorld).applyQuaternion(_qWindInv.copy(thoraxDeltaQ).invert());
  const subSteps = Math.max(1, Math.ceil(dt / 0.008));
  const h = dt / subSteps;
  const mandibleTwitch = idleBlend * 0.09 * Math.max(0, Math.sin(elapsed * 3.1) * Math.sin(elapsed * 11.7));
  let handledMandibles = false;

  for (const sp of springs) {
    const info = boneInfo.get(sp.bone);
    let tx = 0, ty = 0, fx = 0, fy = 0;

    if (sp.isMandible) {
      handledMandibles = true;
      ty = sp.side * mandibleTwitch;
    } else {
      // Torque = restDirBody x (-linAccBody + windBody * windSus) + angular inertia
      _vB.copy(linAccBody).multiplyScalar(-0.18 / S).addScaledVector(windBody, sp.windSus);
      _vC.crossVectors(info.restDirBody, _vB);
      const tipBoost = sp.isTip ? 1.45 : 1.0;
      fx = (_vC.x - angAccPitch * 0.14) * tipBoost;
      fy = (_vC.y - angAccYaw * 0.16) * tipBoost;

      if (sp.isAnt) {
        const f1 = sp.side > 0 ? 1.3 : 1.7;
        const f2 = sp.side > 0 ? 2.1 : 1.5;
        tx += idleBlend * (sp.isTip ? 0.16 : 0.10) * Math.sin(elapsed * f1 + sp.side);
        ty += idleBlend * (sp.isTip ? 0.18 : 0.12) * Math.cos(elapsed * f2 + (sp.isTip ? 1.2 : 0));
      } else {
        if (sp.isTip) tx += idleBlend * 0.055 * Math.sin(elapsed * 2.3); // idle breathing
        if (swimMode) {
          const ph = swimPhase * Math.PI * 2 - (sp.isTip ? 0.85 : 0);
          tx += 0.16 * Math.sin(ph);
          ty += 0.12 * Math.cos(ph * 0.5);
        }
      }
    }

    stepSpring(sp, tx, ty, fx, fy, subSteps, h);
    applyCanonicalDelta(sp.bone, sp.ax, sp.ay, 0);
    clampBone(sp.bone);
  }

  // Fallback idle mandible twitch if mandibles exist in rig but not in SPEC.springs
  if (!handledMandibles) {
    for (const [name, sign] of [['Mandible_L', 1], ['Mandible_R', -1]]) {
      const b = bones[name];
      if (!b || !boneInfo.get(b)) continue;
      const lim = LIMIT_TABLE.limits[name];
      const yaw = lim?.y ? clamp(sign * mandibleTwitch, lim.y[0], lim.y[1]) : sign * mandibleTwitch;
      applyCanonicalDelta(b, 0, yaw, 0);
      clampBone(b);
    }
  }
}

// --- Flight (dragonfly / mantis): hover/cruise, banking, wing flapping, springs on the tail ---
let flyAlt = 0, flyVy = 0, flyPitch = 0, flyRoll = 0, flapPhase = 0;
function animateFlight(dt) {
  frameSolverClamps = 0;
  const F = SPEC.flight;
  const fwdIn = (keys.KeyW ? 1 : 0) - (keys.KeyS ? 1 : 0);
  const strafeIn = (keys.KeyE ? 1 : 0) - (keys.KeyQ ? 1 : 0);
  const turnIn = (keys.KeyA ? 1 : 0) - (keys.KeyD ? 1 : 0);
  const climbIn = (keys.Space ? 1 : 0) - ((keys.ControlLeft || keys.KeyC) ? 1 : 0);
  const boost = (keys.ShiftLeft || keys.ShiftRight) ? F.boostMultiplier : 1;
  const maxSpeed = F.cruiseSpeedStuds * S * boost;
  angVel += (turnIn * degToRad(F.turnRateDeg) - angVel) * expAlpha(8, dt);
  antYaw = wrapAngle(antYaw + angVel * dt);
  const moveLen = Math.hypot(fwdIn, strafeIn), mf = moveLen > 1 ? fwdIn / moveLen : fwdIn, ms = moveLen > 1 ? strafeIn / moveLen : strafeIn;
  const targetVel = _vA.set((-Math.sin(antYaw) * mf + Math.cos(antYaw) * ms) * maxSpeed, 0, (-Math.cos(antYaw) * mf - Math.sin(antYaw) * ms) * maxSpeed);
  vel.lerp(targetVel, expAlpha(moveLen > 0 ? 3.5 : 2.2, dt));
  antPos.addScaledVector(vel, dt);
  antPos.x = clamp(antPos.x, -26 * S, 26 * S); antPos.z = clamp(antPos.z, -26 * S, 26 * S);
  if (flyAlt === 0) flyAlt = (F.hoverHeightStuds ?? 1.2) * S;
  flyVy += ((climbIn * F.climbSpeedStuds * S) - flyVy) * expAlpha(4, dt);
  const minAlt = WALKFLY ? restThoraxAboveGround : 0.6 * S;
  flyAlt = clamp(flyAlt + flyVy * dt, minAlt, 14 * S) + Math.sin(elapsed * 2.1) * 0.0015 * S;
  if (WALKFLY) {
    for (const leg of legs) for (const b of [leg.coxa, leg.femur, leg.tibia, leg.tarsus]) b.quaternion.slerp(boneInfo.get(b).restQ, expAlpha(10, dt));   // legs relax while airborne
    if (flyAlt <= minAlt + 0.02 * S && flyVy <= 0.05 * S && !keys.Space) {   // touchdown
      flying = false; flyAlt = 0; flyVy = 0; landDipVel = -2.4 * S; inAir = false; jumpY = 0;
      for (const leg of legs) {
        leg.swinging = false;
        _vB.copy(leg.restOffset).applyAxisAngle(UP, antYaw).add(antPos);
        sampleGround(_vB.x, _vB.z, leg.plantedPos, leg.plantedNormal, S);
        leg.targetPos.copy(leg.plantedPos); leg.targetNormal.copy(leg.plantedNormal);
      }
    }
  }
  const sp = clamp(vel.length() / Math.max(maxSpeed / boost, 1e-4), 0, 1.6);
  // body attitude: pitch forward with speed, bank into turns / strafe (bank in the yaw frame)
  const fwdVel = -(vel.x * Math.sin(antYaw) + vel.z * Math.cos(antYaw)), sideVel = vel.x * Math.cos(antYaw) - vel.z * Math.sin(antYaw);
  const tPitch = clamp(-fwdVel / (maxSpeed / boost) * degToRad(F.maxPitchDeg), -degToRad(F.maxPitchDeg), degToRad(F.maxPitchDeg));
  const tRoll = clamp(-angVel * 0.55 - sideVel / (maxSpeed / boost) * 0.35, -degToRad(F.maxBankDeg), degToRad(F.maxBankDeg));
  flyPitch += (tPitch - flyPitch) * expAlpha(5, dt); flyRoll += (tRoll - flyRoll) * expAlpha(5, dt);
  _qYaw.setFromAxisAngle(UP, antYaw); _eTilt.set(flyPitch, 0, flyRoll, 'YXZ'); _qTilt.setFromEuler(_eTilt);
  const thoraxDeltaQ = _qThoraxDelta.copy(_qYaw).multiply(_qTilt);
  const bodyUp = _vBodyUp.copy(UP).applyQuaternion(thoraxDeltaQ).normalize();
  const ground = _vB; sampleGround(antPos.x, antPos.z, ground, null, S);
  if (bones.HumanoidRootPart) {
    const rInfo = boneInfo.get(bones.HumanoidRootPart);
    setBoneWorldPose(bones.HumanoidRootPart, _vA.set(antPos.x, ground.y, antPos.z), _qB.copy(_qYaw).multiply(rInfo.restWorldQ));
  }
  const thxWorldPos = new THREE.Vector3(antPos.x, ground.y + flyAlt, antPos.z).add(_vA.copy(thoraxHorizOffset).applyAxisAngle(UP, antYaw));
  if (bones.Thorax) {
    const tInfo = boneInfo.get(bones.Thorax);
    setBoneWorldPose(bones.Thorax, thxWorldPos, _qB.copy(thoraxDeltaQ).multiply(tInfo.restWorldQ));
    clampBone(bones.Thorax);
  }

  // Inertial accelerations & wind (computed before springs so Prothorax/Abdomen/Antenna share current frame)
  thoraxVel.copy(thxWorldPos).sub(prevThoraxPos).divideScalar(dt);
  _vA.copy(thoraxVel).sub(prevThoraxVel).divideScalar(dt).applyQuaternion(_qB.copy(thoraxDeltaQ).invert());
  linAccBody.lerp(_vA, expAlpha(14, dt)); prevThoraxPos.copy(thxWorldPos); prevThoraxVel.copy(thoraxVel);
  angAccYaw += (((angVel - prevAngVel) / dt) - angAccYaw) * expAlpha(14, dt); prevAngVel = angVel;
  const gustMag = windMode ? (2.2 + 1.2 * Math.sin(elapsed * 0.7)) : 0.05, gustAng = 0.6 + 0.45 * Math.sin(elapsed * 0.35);
  windWorld.set(Math.cos(gustAng) * gustMag, 0, Math.sin(gustAng) * gustMag);
  const idleBlend = clamp(1 - sp * 2, 0, 1);

  // Hierarchy-ordered: Prothorax -> Head -> Raptorial legs -> Secondary springs -> Wings
  updateProthoraxAndHead(dt, thoraxDeltaQ, idleBlend, -flyPitch * 0.6, clamp(angVel * 0.12, -0.5, 0.5), -flyRoll * 0.25);
  updateRaptorialLegs(thoraxDeltaQ, idleBlend * 0.5);
  updateSecondaryMotion(dt, thoraxDeltaQ, bodyUp, idleBlend);

  // Wings: flap about the body-forward axis (canonical Z); clamped to wing spec limits
  const hz = F.flapHz * (1 + 0.25 * Math.min(sp, 1.5));
  flapPhase += dt * hz * Math.PI * 2;
  for (const wn of WING_BONES) {
    const wb = bones[wn], wi = boneInfo.get(wb); if (!wb || !wi) continue;
    const side = wn.includes('_L_') ? 1 : -1, hind = wn.endsWith('_2') ? Math.PI : 0;
    const rawAng = -side * (degToRad(F.flapAmplitudeDeg) * Math.sin(flapPhase + hind) + degToRad(F.flapOffsetDeg));   // +offset lifts the wing
    let flapZ = -rawAng; // rotation around body -Z by rawAng == rotation around canonical +Z by -rawAng
    const wLim = LIMIT_TABLE.limits[wn];
    if (wLim?.z) flapZ = clamp(flapZ, wLim.z[0], wLim.z[1]);
    applyCanonicalDelta(wb, 0, 0, flapZ);
    clampBone(wb);
  }

  // Final hierarchy-ordered limit enforcement before render
  const limRes = enforceSkeletonLimits(bones, LIMIT_TABLE, boneInfo, limitState);
  totalEnforceClamps += limRes.clampedCount;
  if (limRes.clampedCount > peakEnforceClamps) peakEnforceClamps = limRes.clampedCount;
  window.__VIEWER_STATS__ = {
    mode: 'flight', legFlipFrames,
    enforceClamped: limRes.clampedCount, solverClamped: frameSolverClamps,
    totalEnforceClamps, peakEnforceClamps,
  };

  const camDelta = _vA.copy(thxWorldPos).sub(controls.target).multiplyScalar(expAlpha(8, dt));
  controls.target.add(camDelta); camera.position.add(camDelta); controls.update();
  keyLight.target.position.copy(thxWorldPos); keyLight.position.set(thxWorldPos.x + 6 * S, 10 * S, thxWorldPos.z + 5 * S); keyLight.target.updateMatrixWorld();
  renderer.render(scene, camera);
  const flags = [windMode && 'Wind', showSkel && 'Skel'].filter(Boolean).join(' ');
  hud.textContent = `Controls: W/S Fly | A/D Turn | Q/E Strafe | Space Up | Ctrl/C Down (touch the ground to land) | Shift Boost\n          F Wind | Tab Skeleton | Mouse Orbit\n` +
    `State: ${sp < 0.05 ? 'Hover' : sp > 1.1 ? 'Dash' : 'Cruise'}${flags ? ` [${flags}]` : ''}   Speed: ${(vel.length() / S).toFixed(2)} studs/s   Alt: ${(flyAlt / S).toFixed(2)}   Wings: ${hz.toFixed(1)} Hz   FPS: ${Math.round(fpsSmooth)}   clamped: ${limRes.clampedCount} (solver: ${frameSolverClamps}, total: ${totalEnforceClamps})` +
    (missingBones.length ? `\nWARN missing bones (${missingBones.length}): ${missingBones.slice(0, 6).join(', ')}` : '');
}

// --- Main Loop ---
const clock = new THREE.Clock();

function animate() {
  requestAnimationFrame(animate);
  const rawDt = clock.getDelta();
  const dt = Math.min(rawDt, 0.05);
  if (rawDt > 1e-4) fpsSmooth += (1 / rawDt - fpsSmooth) * 0.1;
  if (!model || dt <= 0) { renderer.render(scene, camera); return; }
  elapsed += dt;
  if (FLYER || flying) { animateFlight(dt); return; }
  frameSolverClamps = 0;
  for (const wn of WING_BONES) {
    const wb = bones[wn], wi = boneInfo.get(wb);
    if (wb && wi) {
      wb.quaternion.slerp(wi.restQ, expAlpha(10, dt));
      clampBone(wb);
    }
  }   // fold wings back after a flight within wing limits

  // 1) Controls & Movement
  const running = !!(keys.ShiftLeft || keys.ShiftRight) && !coldMode && !swimMode;
  const gait = getGaitSpec(running);
  const fwdIn = (keys.KeyW ? 1 : 0) - (keys.KeyS ? 1 : 0);
  const strafeIn = (keys.KeyE ? 1 : 0) - (keys.KeyQ ? 1 : 0);
  const turnIn = (keys.KeyA ? 1 : 0) - (keys.KeyD ? 1 : 0);

  const nomSpeed = gait.stepLength / Math.max(0.08, gait.cycleSeconds * gait.dutyFactor);
  const modeMult = swimMode ? (SPEC.environment?.water?.speedMultiplier ?? 0.65)
    : (coldMode ? (SPEC.environment?.cold?.speedMultiplier ?? 0.55) : 1.0);
  const maxSpeed = nomSpeed * modeMult;

  angVel += (turnIn * degToRad(100) - angVel) * expAlpha(12, dt);
  antYaw = wrapAngle(antYaw + angVel * dt);

  const moveLen = Math.hypot(fwdIn, strafeIn);
  const mf = moveLen > 1 ? fwdIn / moveLen : fwdIn;
  const ms = moveLen > 1 ? strafeIn / moveLen : strafeIn;
  const targetVel = _vA.set(
    (-Math.sin(antYaw) * mf + Math.cos(antYaw) * ms) * maxSpeed,
    0,
    (-Math.cos(antYaw) * mf - Math.sin(antYaw) * ms) * maxSpeed
  );
  vel.lerp(targetVel, expAlpha(moveLen > 0 ? 9 : 12, dt));
  antPos.addScaledVector(vel, dt);
  antPos.x = clamp(antPos.x, -26 * S, 26 * S);
  antPos.z = clamp(antPos.z, -26 * S, 26 * S);

  // Jump ballistic arc + landing absorption spring
  if (inAir) {
    jumpY += jumpVy * dt;
    jumpVy -= 12 * S * dt;
    if (jumpY <= 0) {
      jumpY = 0; jumpVy = 0; inAir = false;
      landDipVel = -2.4 * S;
      for (const leg of legs) {
        leg.swinging = false;
        _vB.copy(leg.restOffset).applyAxisAngle(UP, antYaw).add(antPos);
        sampleGround(_vB.x, _vB.z, leg.plantedPos, leg.plantedNormal, S);
        leg.targetPos.copy(leg.plantedPos);
        leg.targetNormal.copy(leg.plantedNormal);
      }
    }
  }
  landDipVel += (-140 * landDip - 16 * landDipVel) * dt;
  landDip = clamp(landDip + landDipVel * dt, -0.35 * S, 0.15 * S);

  // Wind gusts
  const gustMag = windMode ? (1.8 + 1.1 * Math.sin(elapsed * 0.7) + 0.6 * Math.sin(elapsed * 1.9 + 1.1)) : 0.05;
  const gustAng = 0.6 + 0.45 * Math.sin(elapsed * 0.35);
  windWorld.set(Math.cos(gustAng) * gustMag, 0.15 * gustMag * Math.sin(elapsed * 1.3), Math.sin(gustAng) * gustMag);

  const centerGround = _vB;
  sampleGround(antPos.x, antPos.z, centerGround, null, S);

  // 2) Gait / Swim / Jump Foot Targets
  const avgLegR = legs.length ? legs.reduce((s, l) => s + l.restOffset.length(), 0) / legs.length : S;
  const effSpeed = Math.max(vel.length(), Math.abs(angVel) * avgLegR);
  const freqScale = clamp(effSpeed / Math.max(nomSpeed, 1e-4), 0.55, 2.0);
  const swingFrac = clamp(1 - gait.dutyFactor, 0.15, 0.5);

  if (swimMode) {
    swimPhase = (swimPhase + dt * (1.2 + 1.4 * (effSpeed / Math.max(nomSpeed, 1e-4)))) % 1;
    const swimY = centerGround.y + gait.bodyHeight * 1.15 + Math.sin(elapsed * 2.5) * 0.04 * S;
    for (const leg of legs) {
      leg.swinging = true;
      const ph = (swimPhase + (leg.group === 0 ? 0 : 0.5) + (leg.index % 3) * 0.12) * Math.PI * 2;
      _vC.copy(leg.restOffset);
      _vC.z += Math.cos(ph) * 0.45 * S;
      _vC.x += leg.side * (0.18 + 0.16 * Math.sin(ph)) * S;
      _vC.applyAxisAngle(UP, antYaw).add(antPos);
      _vC.y = swimY - gait.bodyHeight * 0.25 + 0.14 * S * Math.sin(ph);
      leg.targetPos.copy(_vC);
      leg.targetNormal.copy(UP);
    }
  } else if (inAir) {
    const tuckY = centerGround.y + jumpY + gait.bodyHeight * 0.42;
    for (const leg of legs) {
      leg.swinging = true;
      _vC.copy(leg.restOffset).multiplyScalar(0.68).applyAxisAngle(UP, antYaw).add(antPos);
      _vC.y = tuckY;
      leg.targetPos.lerp(_vC, expAlpha(16, dt));
      leg.targetNormal.copy(UP);
    }
  } else {
    const needSettle = legs.some((l) => {
      _vC.copy(l.restOffset).applyAxisAngle(UP, antYaw).add(antPos);
      return l.swinging || Math.hypot(l.plantedPos.x - _vC.x, l.plantedPos.z - _vC.z) > gait.stepLength * 0.08;
    });
    if (effSpeed > 0.02 * S || needSettle) {
      gaitPhase = (gaitPhase + (dt * freqScale) / gait.cycleSeconds) % 1;
    }

    const groupSwinging = [false, false];
    for (const leg of legs) if (leg.swinging) groupSwinging[leg.group] = true;

    for (const leg of legs) {
      const restW = _vC.copy(leg.restOffset).applyAxisAngle(UP, antYaw).add(antPos);
      const dist = Math.hypot(leg.plantedPos.x - restW.x, leg.plantedPos.z - restW.z);
      const thresh = effSpeed > 0.02 * S ? gait.stepLength * 0.5 : gait.stepLength * 0.08;

      if (!leg.swinging) {
        const inWin = leg.group === 0 ? gaitPhase < swingFrac : (gaitPhase >= 0.5 && gaitPhase < 0.5 + swingFrac);
        const otherBusy = groupSwinging[1 - leg.group];
        if (dist > thresh && !otherBusy && (inWin || dist > gait.stepLength * 0.78)) {
          leg.swinging = true;
          groupSwinging[leg.group] = true;
          leg.swingT = 0;
          leg.swingDur = Math.max(0.07, (gait.cycleSeconds * swingFrac) / freqScale);
          leg.swingStart.copy(leg.plantedPos);
        }
      }

      if (leg.swinging) {
        leg.swingT = Math.min(1, leg.swingT + dt / leg.swingDur);
        const lead = leg.swingDur * 0.5;
        const predYaw = antYaw + angVel * lead;
        _vA.copy(leg.restOffset).applyAxisAngle(UP, predYaw).add(antPos).addScaledVector(vel, lead);
        sampleGround(_vA.x, _vA.z, leg.swingEnd, leg.swingEndNormal, S);
        leg.targetPos.lerpVectors(leg.swingStart, leg.swingEnd, leg.swingT);
        leg.targetPos.y += gait.liftHeight * Math.sin(Math.PI * leg.swingT);
        leg.targetNormal.copy(leg.swingEndNormal);
        if (leg.swingT >= 1) {
          leg.swinging = false;
          leg.plantedPos.copy(leg.swingEnd);
          leg.plantedNormal.copy(leg.swingEndNormal);
          leg.targetPos.copy(leg.plantedPos);
          leg.targetNormal.copy(leg.plantedNormal);
        }
      } else {
        leg.targetPos.copy(leg.plantedPos);
        leg.targetNormal.copy(leg.plantedNormal);
      }
    }
  }

  // 3) Body Height, Pitch/Roll Plane Fit & Pose
  const tiltSpec = SPEC.gait?.bodyTilt || {};
  const maxPitch = degToRad(tiltSpec.maxPitchDeg ?? 28);
  const maxRoll = degToRad(tiltSpec.maxRollDeg ?? 22);
  const tiltSmooth = tiltSpec.smoothing ?? 10;
  const tiltAlpha = tiltSmooth <= 1 ? 1 - Math.pow(Math.max(1e-3, 1 - tiltSmooth), dt * 60) : expAlpha(tiltSmooth, dt);

  const plane = swimMode ? { avgY: centerGround.y, pitch: 0, roll: 0 } : fitGroundPlane(antYaw);
  const targetPitch = swimMode ? 0 : clamp(plane.pitch, -maxPitch, maxPitch);
  const targetRoll = swimMode ? 0 : clamp(plane.roll, -maxRoll, maxRoll);
  bodyPitch += (targetPitch - bodyPitch) * tiltAlpha;
  bodyRoll += (targetRoll - bodyRoll) * tiltAlpha;

  const crouchDrop = coldMode ? (SPEC.environment?.cold?.crouchOffsetStuds != null ? SPEC.environment.cold.crouchOffsetStuds * S : gait.bodyHeight * 0.28) : 0;
  const speedRatio = clamp(effSpeed / Math.max(nomSpeed, 1e-4), 0, 1);
  const bob = (!inAir && !swimMode) ? getBodyBobAmp(running) * Math.sin(gaitPhase * Math.PI * 4) * speedRatio : 0;
  const desiredBodyY = swimMode
    ? centerGround.y + gait.bodyHeight * 1.15 + Math.sin(elapsed * 2.5) * 0.04 * S
    : plane.avgY + gait.bodyHeight - crouchDrop + bob + landDip;
  smoothBodyY += (desiredBodyY - smoothBodyY) * expAlpha(14, dt);
  const finalBodyY = smoothBodyY + jumpY;

  const trembleAmp = coldMode ? degToRad(SPEC.environment?.cold?.trembleAmpDeg ?? 1.8) : 0;
  const trP = trembleAmp * Math.sin(elapsed * 47);
  const trR = trembleAmp * Math.cos(elapsed * 39);
  const trY = trembleAmp * 0.7 * Math.sin(elapsed * 53);

  _qYaw.setFromAxisAngle(UP, antYaw);
  _eTilt.set(bodyPitch + trP, trY, bodyRoll + trR, 'YXZ');
  _qTilt.setFromEuler(_eTilt);
  const thoraxDeltaQ = _qThoraxDelta.copy(_qYaw).multiply(_qTilt);
  const bodyUp = _vBodyUp.copy(UP).applyQuaternion(thoraxDeltaQ).normalize();

  // Place HumanoidRootPart on the ground, Thorax with height + pitch/roll
  if (bones.HumanoidRootPart) {
    const rInfo = boneInfo.get(bones.HumanoidRootPart);
    setBoneWorldPose(
      bones.HumanoidRootPart,
      _vA.set(antPos.x, centerGround.y, antPos.z),
      _qB.copy(_qYaw).multiply(rInfo.restWorldQ)
    );
  }
  const thxWorldPos = new THREE.Vector3(antPos.x, finalBodyY, antPos.z)
    .add(_vA.copy(thoraxHorizOffset).applyAxisAngle(UP, antYaw));
  if (bones.Thorax) {
    const tInfo = boneInfo.get(bones.Thorax);
    setBoneWorldPose(bones.Thorax, thxWorldPos, _qB.copy(thoraxDeltaQ).multiply(tInfo.restWorldQ));
    clampBone(bones.Thorax);
  }

  // Inertial accelerations & idle blend (computed before Prothorax & secondary springs)
  thoraxVel.copy(thxWorldPos).sub(prevThoraxPos).divideScalar(dt);
  _vA.copy(thoraxVel).sub(prevThoraxVel).divideScalar(dt).applyQuaternion(_qB.copy(thoraxDeltaQ).invert());
  linAccBody.lerp(_vA, expAlpha(14, dt));
  prevThoraxPos.copy(thxWorldPos);
  prevThoraxVel.copy(thoraxVel);

  pitchVel = (bodyPitch - prevBodyPitch) / dt;
  angAccPitch += ((pitchVel - prevPitchVel) / dt - angAccPitch) * expAlpha(14, dt);
  angAccYaw += ((angVel - prevAngVel) / dt - angAccYaw) * expAlpha(14, dt);
  prevBodyPitch = bodyPitch; prevPitchVel = pitchVel; prevAngVel = angVel;

  const idleBlend = clamp(1 - effSpeed / Math.max(0.15 * nomSpeed, 1e-4), 0, 1);

  // 4) Solve Walking Legs + Measure Foot Slips & Leg Flips
  let slipSum = 0, slipCount = 0, anyFlip = false;
  for (const leg of legs) {
    const { flipped, actualFoot } = solveLegIK(leg, thoraxDeltaQ, bodyUp);
    if (flipped) anyFlip = true;
    const isPlanted = !leg.swinging && !inAir && !swimMode;
    if (isPlanted && leg.wasPlanted) {
      slipSum += Math.hypot(actualFoot.x - leg.prevActualFoot.x, actualFoot.z - leg.prevActualFoot.z) / dt * 1000;
      slipCount++;
    }
    leg.prevActualFoot.copy(actualFoot);
    leg.wasPlanted = isPlanted;
    leg.dot.position.copy(leg.targetPos);
    leg.dot.material.color.setHex(leg.swinging ? 0xff3344 : 0x33ee66);
  }
  if (slipCount > 0) slipSmoothMm += (slipSum / slipCount - slipSmoothMm) * 0.15;
  else slipSmoothMm *= 0.9;
  if (anyFlip) legFlipFrames++;

  // 5) Hierarchy-Ordered Prothorax -> Head -> Raptorial Forelegs -> Secondary Springs
  updateProthoraxAndHead(
    dt,
    thoraxDeltaQ,
    idleBlend,
    trP * 1.2 - bodyPitch * 0.25,
    clamp(angVel * 0.12, -0.5, 0.5) + trY * 1.2,
    -bodyRoll * 0.25
  );
  updateRaptorialLegs(thoraxDeltaQ, idleBlend);
  updateSecondaryMotion(dt, thoraxDeltaQ, bodyUp, idleBlend);

  // 6) Final Hierarchy-Ordered Limit Enforcement Before Render
  const limRes = enforceSkeletonLimits(bones, LIMIT_TABLE, boneInfo, limitState);
  totalEnforceClamps += limRes.clampedCount;
  if (limRes.clampedCount > peakEnforceClamps) peakEnforceClamps = limRes.clampedCount;
  window.__VIEWER_STATS__ = {
    mode: 'ground', legFlipFrames, slipSmoothMm,
    enforceClamped: limRes.clampedCount, solverClamped: frameSolverClamps,
    totalEnforceClamps, peakEnforceClamps,
  };

  // 7) Follow Camera & Shadow Light
  const camDelta = _vA.copy(thxWorldPos).sub(controls.target).multiplyScalar(expAlpha(8, dt));
  controls.target.add(camDelta);
  camera.position.add(camDelta);
  controls.update();

  keyLight.target.position.copy(thxWorldPos);
  keyLight.position.set(thxWorldPos.x + 6 * S, thxWorldPos.y + 10 * S, thxWorldPos.z + 5 * S);
  keyLight.target.updateMatrixWorld();

  renderer.render(scene, camera);

  // 8) HUD
  const state = swimMode ? 'Swim' : inAir ? 'Jump' : coldMode ? 'Crouch'
    : effSpeed <= 0.03 * S ? 'Idle' : running ? 'Run' : 'Walk';
  const flags = [coldMode && 'Cold', windMode && 'Wind', slopeMode && 'Slope', showSkel && 'Skel'].filter(Boolean).join(' ');
  const warn = missingBones.length ? `\nWARN missing bones (${missingBones.length}): ${missingBones.slice(0, 6).join(', ')}${missingBones.length > 6 ? '...' : ''}` : '';
  hud.textContent =
    `Controls: W/S Move | A/D Turn | Q/E Strafe | Shift Run | Space Jump\n` +
    `          R Cold/Crouch | F Wind | T Swim | G Slope | Tab Skeleton | Mouse Orbit\n` +
    `State: ${state}${flags ? ` [${flags}]` : ''}   Speed: ${(vel.length() / S).toFixed(2)} studs/s   FPS: ${Math.round(fpsSmooth)}\n` +
    `foot slips: ${slipSmoothMm.toFixed(1)} mm   leg flips: ${legFlipFrames}   clamped: ${limRes.clampedCount} (solver: ${frameSolverClamps}, total: ${totalEnforceClamps})${warn}`;
}

// --- Bootstrap ---
if (!GLB_B64) {
  hud.textContent = 'Error: window.__GLB_B64__ is empty.';
} else {
  new GLTFLoader().parse(
    base64ToArrayBuffer(GLB_B64),
    '',
    (gltf) => { initRig(gltf); animate(); },
    (err) => { hud.textContent = `GLB load error: ${err?.message || err}`; }
  );
}
