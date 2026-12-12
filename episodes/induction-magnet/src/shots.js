import * as THREE from 'three';
import { makeHuman } from '../../../engines/zach-d-films/src/human.js';
import { glowSprite, sparks } from '../../../engines/zach-d-films/src/props.js';
import { lerp, smooth, easeOut, easeInOut, range, V, cam, place, shake } from '../../../engines/zach-d-films/src/anim.js';
import {
  woodenTable,
  panStand,
  castIronPan,
  horseshoeMagnet,
  magneticFieldRings,
  forceArrows,
  thermometer3D,
  engineerHardHat,
  ideaLightbulb,
  inductionCooktop,
  counterPanel3D,
  heatParticles,
} from './props.js';

export const DURATION = 35.50;

export const CAPTIONS = [
  [0.0, 'How can a'], [0.7, 'cold stove'], [1.4, 'boil water'], [2.1, 'in seconds', 3.3],
  [3.4, 'If you spin'], [4.3, 'a horseshoe magnet'], [5.4, 'under a pan', 6.8],
  [6.9, 'invisible waves'], [8.0, 'shoot straight'], [8.9, 'into the iron', 10.2],
  [10.3, 'Electrical resistance'], [11.7, 'fights back'], [12.6, 'inside the metal', 14.0],
  [14.1, 'turning friction'], [15.2, 'into intense'], [16.1, 'glowing heat', 17.3],
  [17.4, 'Engineers realized'], [18.5, 'they needed'], [19.4, 'no fire', 20.9],
  [21.0, 'Glass cooktops'], [22.1, 'hide wound'], [23.0, 'copper coils', 24.4],
  [24.5, 'flipping fields'], [25.6, 'twenty thousand'], [26.8, 'times a second', 28.1],
  [28.2, 'So the pan'], [29.3, 'becomes the'], [30.2, 'heating element', 31.7],
  [31.8, 'Zero flames'], [32.9, 'just pure'], [33.8, 'magnetic physics', 35.3],
];

export const FADES = [[17.15, 17.35, 17.45, 17.65]];

export const SHOT_SFX = [
  { time: 3.4, type: 'whoosh' },
  { time: 6.9, type: 'pop' },
  { time: 10.3, type: 'thud' },
  { time: 14.1, type: 'rise' },
  { time: 17.4, type: 'pop' },
  { time: 21.0, type: 'whoosh' },
  { time: 24.5, type: 'rise' },
  { time: 28.2, type: 'thud' },
  { time: 31.8, type: 'whoosh' },
];

// Shot 1: Studio table + pan on stand + spinning horseshoe magnet underneath
function shot1({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.8, backdrop: 'studio-sky' });
  const table = woodenTable();
  scene.add(table);

  const stand = panStand();
  stand.position.set(0, 0.76, 0);
  scene.add(stand);

  const pan = castIronPan();
  pan.position.set(0, 1.21, 0);
  scene.add(pan);

  const magnet = horseshoeMagnet();
  magnet.position.set(0, 0.94, 0);
  scene.add(magnet);

  const c = cam(36);
  return {
    scene,
    camera: c,
    update(t) {
      magnet.rotation.y = t * 5.2;
      pan.setHeat(0.05);
      const k = easeInOut(range(t, 0, 3.4));
      const s = shake(t, 0.25, 1);
      place(
        c,
        [lerp(-0.95, 0.28, k) + s[0], lerp(1.52, 1.38, k) + s[1], lerp(1.95, 1.55, k)],
        [0.04, 1.12, 0]
      );
      return { dof: { focus: c.position.distanceTo(V(0, 1.12, 0)), aperture: 0.0025, maxblur: 0.007 }, bloom: 0.25 };
    },
  };
}

// Shot 2: Low-angle macro push on spinning horseshoe magnet
function shot2({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.2, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const stand = panStand();
  stand.position.set(0, 0.76, 0);
  scene.add(stand);

  const pan = castIronPan();
  pan.position.set(0, 1.21, 0);
  scene.add(pan);

  const magnet = horseshoeMagnet();
  magnet.position.set(0, 0.94, 0);
  scene.add(magnet);

  const nGlow = glowSprite(0xff4444, 0.25);
  const sGlow = glowSprite(0x3b82f6, 0.25);
  magnet.add(nGlow, sGlow);
  nGlow.position.set(-0.11, 0.17, 0);
  sGlow.position.set(0.11, 0.17, 0);

  const c = cam(34);
  return {
    scene,
    camera: c,
    update(t) {
      magnet.rotation.y = t * 14.0;
      const pulse = 0.5 + 0.5 * Math.sin(t * 10);
      nGlow.material.opacity = 0.45 + 0.4 * pulse;
      sGlow.material.opacity = 0.45 + 0.4 * pulse;
      const k = easeInOut(range(t, 0, 3.5));
      place(c, [lerp(0.52, -0.35, k), lerp(1.06, 1.02, k), lerp(0.88, 0.72, k)], [0, 1.03, 0]);
      return { dof: { focus: c.position.distanceTo(V(0, 1.02, 0)), aperture: 0.005, maxblur: 0.01 }, bloom: 0.55 };
    },
  };
}

// Shot 3: Glowing concentric magnetic field rings pulsing into the pan
function shot3({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.4, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const stand = panStand();
  stand.position.set(0, 0.76, 0);
  scene.add(stand);

  const pan = castIronPan();
  pan.position.set(0, 1.21, 0);
  scene.add(pan);

  const magnet = horseshoeMagnet();
  magnet.position.set(0, 0.92, 0);
  scene.add(magnet);

  const rings = magneticFieldRings(6, 0x38bdf8);
  rings.position.set(0, 0.96, 0);
  scene.add(rings);

  const c = cam(35);
  return {
    scene,
    camera: c,
    update(t) {
      magnet.rotation.y = t * 16.0;
      rings.update(t, 0.34);
      pan.setHeat(range(t, 1.0, 3.4) * 0.25);
      const k = easeInOut(range(t, 0, 3.4));
      place(c, [lerp(-0.65, 0.48, k), lerp(1.18, 1.28, k), lerp(1.12, 1.02, k)], [0, 1.12, 0]);
      return { dof: { focus: c.position.distanceTo(V(0, 1.12, 0)), aperture: 0.003, maxblur: 0.008 }, bloom: 0.7 };
    },
  };
}

// Shot 4: Glowing red 3D force arrows + sparks showing electrical resistance
function shot4({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.0, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const stand = panStand();
  stand.position.set(0, 0.76, 0);
  scene.add(stand);

  const pan = castIronPan();
  pan.position.set(0, 1.21, 0);
  scene.add(pan);

  const arrows = forceArrows(6);
  arrows.position.set(0, 1.13, 0);
  scene.add(arrows);

  const sp = sparks(90, {
    speed: 0.65,
    spread: 1.8,
    gravity: -0.9,
    life: 0.75,
    size: 0.018,
    color: [1.0, 0.42, 0.15],
    seed: 19,
  });
  sp.position.set(0, 1.2, 0);
  scene.add(sp);

  const c = cam(34);
  return {
    scene,
    camera: c,
    update(t) {
      arrows.update(t);
      pan.setHeat(0.25 + range(t, 0, 3.8) * 0.45);
      // Periodic deterministic burst
      sp.update(t % 0.85);
      const k = easeInOut(range(t, 0, 3.8));
      const jolt = shake(t, 0.8, 7);
      place(c, [lerp(0.55, -0.25, k) + jolt[0], lerp(1.1, 1.16, k) + jolt[1], lerp(0.95, 0.82, k)], [0, 1.17, 0]);
      return { dof: { focus: c.position.distanceTo(V(0, 1.17, 0)), aperture: 0.004, maxblur: 0.009 }, bloom: 0.85 };
    },
  };
}

// Shot 5: Top-down pan glowing hot + rising 3D thermometer mercury bar
function shot5({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.2, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const stand = panStand();
  stand.position.set(-0.12, 0.76, 0);
  scene.add(stand);

  const pan = castIronPan();
  pan.position.set(-0.12, 1.21, 0);
  scene.add(pan);

  const therm = thermometer3D();
  therm.position.set(0.42, 1.38, 0.06);
  therm.rotation.y = -0.22;
  scene.add(therm);

  const heatPts = heatParticles(38, 12);
  heatPts.position.set(-0.12, 1.22, 0);
  scene.add(heatPts);

  const c = cam(35);
  return {
    scene,
    camera: c,
    update(t) {
      const heat = smooth(range(t, 0.1, 2.8));
      pan.setHeat(0.55 + heat * 0.45);
      therm.setLevel(0.15 + heat * 0.83);
      heatPts.update(t);
      const k = easeInOut(range(t, 0, 3.3));
      place(c, [lerp(0.05, 0.14, k), lerp(1.92, 1.68, k), lerp(1.18, 1.02, k)], [0.08, 1.26, 0]);
      return { dof: { focus: c.position.distanceTo(V(0.08, 1.26, 0)), aperture: 0.003, maxblur: 0.007 }, bloom: 0.8 };
    },
  };
}

// Shot 6: Stylized 3D engineer in yellow hard hat + glowing lightbulb pop
function shot6({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.5, backdrop: 'studio-sky' });
  const eng = makeHuman('plate');
  eng.root.position.set(0, 0, 0);
  eng.root.rotation.y = 0.2;
  scene.add(eng.root);

  const hat = engineerHardHat();
  hat.position.set(0, 0.165, 0);
  eng.j.head.add(hat);

  const bulb = ideaLightbulb();
  bulb.position.set(0, 2.02, 0.05);
  scene.add(bulb);

  const c = cam(36);
  return {
    scene,
    camera: c,
    update(t) {
      const pop = easeOut(range(t, 0.75, 1.35));
      const bounce = pop > 0 ? Math.sin(pop * Math.PI) * 0.18 + pop : 0;
      bulb.scale.setScalar(Math.max(0.001, bounce));
      bulb.position.y = 1.92 + pop * 0.14;
      bulb.setGlow(pop);

      eng.setPose({
        lSh: [0.05, 0, 0.18],
        rSh: [-0.9 * pop, 0, -0.25],
        lEl: [-0.3, 0, 0],
        rEl: [-1.1 * pop, 0, 0],
        chest: [Math.sin(t * 2) * 0.015, 0, 0],
        neck: [-0.08 * pop, -0.1, 0],
        head: [-0.06 * pop, 0.05, 0],
      });
      eng.setMouth(pop * 0.75);

      const k = easeInOut(range(t, 0, 3.6));
      place(c, [lerp(-0.35, 0.25, k), lerp(1.52, 1.58, k), lerp(1.85, 1.55, k)], [0, 1.52, 0]);
      return { dof: { focus: c.position.distanceTo(V(0, 1.52, 0)), aperture: 0.0025, maxblur: 0.006 }, bloom: 0.65 };
    },
  };
}

// Shot 7: Cutaway black glass cooktop revealing glowing blue spiral copper coils
function shot7({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.4, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const cooktop = inductionCooktop();
  cooktop.position.set(0, 0.76, 0);
  scene.add(cooktop);

  const c = cam(34);
  return {
    scene,
    camera: c,
    update(t) {
      const cut = easeInOut(range(t, 0.55, 2.35));
      cooktop.setCutaway(cut);
      cooktop.setCoilPulse(0.45 + 0.4 * Math.sin(t * 8));
      const k = easeInOut(range(t, 0, 3.5));
      place(c, [lerp(-0.7, 0.42, k), lerp(1.48, 1.62, k), lerp(1.38, 1.12, k)], [0, 0.88, 0]);
      return { dof: { focus: c.position.distanceTo(V(0, 0.88, 0)), aperture: 0.003, maxblur: 0.008 }, bloom: 0.75 };
    },
  };
}

// Shot 8: Macro glowing coil + animated 3D counter climbing to 20,000 TIMES/SECOND
function shot8({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.2, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const cooktop = inductionCooktop();
  cooktop.position.set(0, 0.76, 0);
  cooktop.setCutaway(1);
  scene.add(cooktop);

  const rings = magneticFieldRings(5, 0x38bdf8);
  rings.position.set(0, 0.86, 0);
  scene.add(rings);

  const counter = counterPanel3D();
  counter.position.set(0, 1.38, 0);
  scene.add(counter);

  const c = cam(34);
  return {
    scene,
    camera: c,
    update(t) {
      const countP = easeOut(range(t, 0.25, 2.55));
      counter.setValue(countP * 20000, 'TIMES / SECOND');
      cooktop.setCoilPulse(0.6 + 0.4 * Math.sin(t * 24));
      rings.update(t * 1.9, 0.36);

      const k = easeInOut(range(t, 0, 3.7));
      place(c, [lerp(-0.32, 0.24, k), lerp(1.22, 1.32, k), lerp(1.42, 1.24, k)], [0, 1.15, 0]);
      counter.lookAt(c.position);
      return { dof: { focus: c.position.distanceTo(V(0, 1.18, 0)), aperture: 0.002, maxblur: 0.005 }, bloom: 0.85 };
    },
  };
}

// Shot 9: Pan lowered onto glowing coil + swirling currents + subtle impact shake
function shot9({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.4, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const cooktop = inductionCooktop();
  cooktop.position.set(0, 0.76, 0);
  cooktop.setCutaway(0.15);
  scene.add(cooktop);

  const pan = castIronPan();
  scene.add(pan);

  const rings = magneticFieldRings(5, 0x38bdf8);
  rings.position.set(0, 0.87, 0);
  scene.add(rings);

  const sp = sparks(70, {
    speed: 0.45,
    spread: 1.5,
    gravity: -0.5,
    life: 0.7,
    size: 0.015,
    color: [0.3, 0.85, 1.0],
    seed: 29,
  });
  sp.position.set(0, 0.89, 0);
  scene.add(sp);

  const c = cam(34);
  return {
    scene,
    camera: c,
    update(t) {
      const dropP = easeOut(range(t, 0.15, 1.05));
      const panY = lerp(1.36, 0.89, dropP);
      pan.position.set(0, panY, 0);
      pan.setHeat(range(t, 0.9, 3.5));
      cooktop.setCoilPulse(0.7 + 0.3 * Math.sin(t * 18));
      rings.update(t * 1.4, 0.18);
      sp.update(Math.max(-1, t - 1.0));

      const hitShake = t > 1.0 && t < 1.55 ? shake(t, 1.4 * (1 - (t - 1.0) / 0.55), 13) : shake(t, 0.2, 5);
      const k = easeInOut(range(t, 0, 3.6));
      place(c, [lerp(0.55, -0.35, k) + hitShake[0], lerp(1.36, 1.24, k) + hitShake[1], lerp(1.42, 1.15, k)], [0, 0.95, 0]);
      return { dof: { focus: c.position.distanceTo(V(0, 0.95, 0)), aperture: 0.003, maxblur: 0.007 }, bloom: 0.8 };
    },
  };
}

// Shot 10: Hero pull-back — pan glowing hot while glass rim stays cool
function shot10({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.8, backdrop: 'studio-sky' });
  scene.add(woodenTable());

  const cooktop = inductionCooktop();
  cooktop.position.set(0, 0.76, 0);
  cooktop.setCutaway(0);
  scene.add(cooktop);

  const pan = castIronPan();
  pan.position.set(0, 0.89, 0);
  scene.add(pan);

  const heatPts = heatParticles(50, 99);
  heatPts.position.set(0, 0.92, 0);
  scene.add(heatPts);

  const c = cam(36);
  return {
    scene,
    camera: c,
    update(t) {
      pan.setHeat(0.95);
      cooktop.setCoilPulse(0.75 + 0.25 * Math.sin(t * 12));
      heatPts.update(t);
      const k = easeInOut(range(t, 0, 3.7));
      place(c, [lerp(-0.25, 0.15, k), lerp(1.38, 1.62, k), lerp(1.22, 1.85, k)], [0, 1.0, 0]);
      return { dof: { focus: c.position.distanceTo(V(0, 1.0, 0)), aperture: 0.002, maxblur: 0.006 }, bloom: 0.7 };
    },
  };
}

export const SHOTS = [
  { start: 0.0, end: 3.4, build: shot1 },
  { start: 3.4, end: 6.9, build: shot2 },
  { start: 6.9, end: 10.3, build: shot3 },
  { start: 10.3, end: 14.1, build: shot4 },
  { start: 14.1, end: 17.4, build: shot5 },
  { start: 17.4, end: 21.0, build: shot6 },
  { start: 21.0, end: 24.5, build: shot7 },
  { start: 24.5, end: 28.2, build: shot8 },
  { start: 28.2, end: 31.8, build: shot9 },
  { start: 31.8, end: 35.5, build: shot10 },
];
