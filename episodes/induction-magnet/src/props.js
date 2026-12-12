import * as THREE from 'three';
import { materials } from '../../../engines/zach-d-films/src/materials.js';
import { glowSprite } from '../../../engines/zach-d-films/src/props.js';
import { rng } from '../../../engines/zach-d-films/src/textures.js';

function shadowAll(obj) {
  obj.traverse((c) => {
    if (c.isMesh) {
      c.castShadow = true;
      c.receiveShadow = true;
    }
  });
  return obj;
}

export function woodenTable() {
  const M = materials();
  const g = new THREE.Group();
  const top = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.08, 1.4), M.wood);
  top.position.y = 0.72;
  g.add(top);

  const rim = new THREE.Mesh(new THREE.BoxGeometry(2.24, 0.03, 1.44), M.woodDark);
  rim.position.y = 0.68;
  g.add(rim);

  for (const sx of [-0.95, 0.95]) {
    for (const sz of [-0.55, 0.55]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.68, 0.08), M.woodDark);
      leg.position.set(sx, 0.34, sz);
      g.add(leg);
    }
  }
  return shadowAll(g);
}

export function panStand() {
  const M = materials();
  const g = new THREE.Group();
  const ring = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.014, 12, 40), M.steelDark);
  ring.rotation.x = Math.PI / 2;
  ring.position.y = 0.44;
  g.add(ring);

  for (let i = 0; i < 3; i += 1) {
    const a = (i * Math.PI * 2) / 3 + 0.35;
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.018, 0.44, 12), M.steel);
    leg.position.set(Math.cos(a) * 0.31, 0.22, Math.sin(a) * 0.31);
    g.add(leg);
  }
  return shadowAll(g);
}

export function castIronPan() {
  const M = materials();
  const g = new THREE.Group();

  const ironMat = new THREE.MeshPhysicalMaterial({
    color: 0x262930,
    metalness: 0.85,
    roughness: 0.52,
    clearcoat: 0.15,
  });

  const heatMat = new THREE.MeshStandardMaterial({
    color: 0x2a1410,
    emissive: 0xff4500,
    emissiveIntensity: 0,
    metalness: 0.6,
    roughness: 0.4,
  });

  // Outer pan wall & bottom
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.31, 0.09, 48, 1, true), ironMat);
  wall.position.y = 0.045;
  g.add(wall);

  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.35, 0.012, 12, 48), ironMat);
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.09;
  g.add(rim);

  const bottom = new THREE.Mesh(new THREE.CylinderGeometry(0.31, 0.31, 0.02, 48), heatMat);
  bottom.position.y = 0.01;
  g.add(bottom);

  const innerSurface = new THREE.Mesh(new THREE.CircleGeometry(0.305, 48), heatMat);
  innerSurface.rotation.x = -Math.PI / 2;
  innerSurface.position.y = 0.022;
  g.add(innerSurface);

  // Subtle shimmering water layer inside pan
  const waterMat = new THREE.MeshPhysicalMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.48,
    roughness: 0.12,
    clearcoat: 0.9,
  });
  const water = new THREE.Mesh(new THREE.CylinderGeometry(0.305, 0.295, 0.032, 48), waterMat);
  water.position.y = 0.04;
  g.add(water);

  // Pan handle
  const handle = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.02, 0.045), M.steelDark);
  handle.position.set(0.5, 0.085, 0);
  handle.rotation.z = 0.12;
  g.add(handle);

  const heatGlow = glowSprite(0xff5a1f, 0.9);
  heatGlow.position.set(0, 0.04, 0);
  heatGlow.material.opacity = 0;
  g.add(heatGlow);

  g.setHeat = (intensity) => {
    const k = Math.max(0, Math.min(1, intensity));
    heatMat.emissiveIntensity = k * 2.4;
    heatGlow.material.opacity = k * 0.45;
    heatGlow.scale.setScalar(0.65 + k * 0.55);
  };

  return shadowAll(g);
}

export function horseshoeMagnet() {
  const M = materials();
  const g = new THREE.Group();

  const redMat = new THREE.MeshPhysicalMaterial({ color: 0xef4444, roughness: 0.32, metalness: 0.35, clearcoat: 0.5 });
  const blueMat = new THREE.MeshPhysicalMaterial({ color: 0x2563eb, roughness: 0.32, metalness: 0.35, clearcoat: 0.5 });

  // U-arch split into red & blue halves
  const archLeft = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.034, 16, 28, Math.PI / 2), redMat);
  archLeft.rotation.z = Math.PI / 2;
  g.add(archLeft);

  const archRight = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.034, 16, 28, Math.PI / 2), blueMat);
  archRight.rotation.z = Math.PI;
  g.add(archRight);

  const legL = new THREE.Mesh(new THREE.CylinderGeometry(0.034, 0.034, 0.14, 20), redMat);
  legL.position.set(-0.11, 0.07, 0);
  g.add(legL);

  const legR = new THREE.Mesh(new THREE.CylinderGeometry(0.034, 0.034, 0.14, 20), blueMat);
  legR.position.set(0.11, 0.07, 0);
  g.add(legR);

  const tipL = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.045, 20), M.steelBright);
  tipL.position.set(-0.11, 0.16, 0);
  g.add(tipL);

  const tipR = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 0.045, 20), M.steelBright);
  tipR.position.set(0.11, 0.16, 0);
  g.add(tipR);

  // Rotate magnet so poles face upward cleanly around Y
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.032, 0.08, 16), M.steelDark);
  hub.position.set(0, -0.16, 0);
  g.add(hub);

  return shadowAll(g);
}

export function magneticFieldRings(count = 5, color = 0x38bdf8) {
  const g = new THREE.Group();
  const rings = [];

  for (let i = 0; i < count; i += 1) {
    const mat = new THREE.MeshBasicMaterial({
      color,
      transparent: true,
      opacity: 0.7,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      toneMapped: false,
    });
    const m = new THREE.Mesh(new THREE.TorusGeometry(0.14 + i * 0.038, 0.009, 12, 48), mat);
    m.rotation.x = Math.PI / 2;
    g.add(m);
    rings.push({ mesh: m, mat, phase: i / count });
  }

  g.update = (t, height = 0.42) => {
    for (const r of rings) {
      const p = (t * 0.95 + r.phase) % 1;
      r.mesh.position.y = p * height;
      const sc = 0.65 + p * 0.85;
      r.mesh.scale.set(sc, sc, 1);
      r.mat.opacity = Math.sin(p * Math.PI) * 0.85;
    }
  };
  return g;
}

export function forceArrows(count = 6) {
  const g = new THREE.Group();
  const arrows = [];
  const mat = new THREE.MeshStandardMaterial({
    color: 0xff2e2e,
    emissive: 0xff2222,
    emissiveIntensity: 1.5,
    roughness: 0.25,
  });

  for (let i = 0; i < count; i += 1) {
    const a = new THREE.Group();
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.14, 12), mat);
    const head = new THREE.Mesh(new THREE.ConeGeometry(0.028, 0.065, 16), mat);
    head.position.y = 0.095;
    a.add(shaft, head);

    const ang = (i / count) * Math.PI * 2;
    const rad = 0.18;
    a.position.set(Math.cos(ang) * rad, 0, Math.sin(ang) * rad);
    a.userData = { baseAngle: ang, rad, dir: i % 2 === 0 ? 1 : -1 };
    g.add(a);
    arrows.push(a);
  }

  g.update = (t) => {
    for (let i = 0; i < arrows.length; i += 1) {
      const a = arrows[i];
      const osc = Math.sin(t * 7.5 + i * 1.1);
      const flip = osc >= 0 ? 1 : -1;
      a.rotation.z = flip > 0 ? 0 : Math.PI;
      a.position.y = osc * 0.05;
      const pulse = 0.85 + 0.3 * Math.abs(osc);
      a.scale.setScalar(pulse);
    }
  };
  return g;
}

export function thermometer3D() {
  const M = materials();
  const g = new THREE.Group();

  const body = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.56, 0.045), M.steelBright);
  g.add(body);

  const glass = new THREE.Mesh(
    new THREE.CylinderGeometry(0.022, 0.022, 0.44, 16),
    new THREE.MeshPhysicalMaterial({ color: 0xe2f1ff, transparent: true, opacity: 0.45, roughness: 0.1 })
  );
  glass.position.set(0, 0.03, 0.028);
  g.add(glass);

  const mercMat = new THREE.MeshStandardMaterial({
    color: 0xff2b2b,
    emissive: 0xff2400,
    emissiveIntensity: 1.4,
    roughness: 0.2,
  });

  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.042, 24, 18), mercMat);
  bulb.position.set(0, -0.21, 0.028);
  g.add(bulb);

  const colGeo = new THREE.CylinderGeometry(0.013, 0.013, 1, 14);
  colGeo.translate(0, 0.5, 0);
  const col = new THREE.Mesh(colGeo, mercMat);
  col.position.set(0, -0.19, 0.028);
  g.add(col);

  for (let i = 0; i < 6; i += 1) {
    const tick = new THREE.Mesh(new THREE.BoxGeometry(0.026, 0.006, 0.008), M.gunDark);
    tick.position.set(0.035, -0.12 + i * 0.068, 0.026);
    g.add(tick);
  }

  g.setLevel = (level) => {
    const k = Math.max(0.06, Math.min(1, level));
    col.scale.set(1, k * 0.41, 1);
  };
  g.setLevel(0.1);
  return shadowAll(g);
}

export function engineerHardHat() {
  const g = new THREE.Group();
  const hatMat = new THREE.MeshPhysicalMaterial({ color: 0xfacc15, roughness: 0.32, clearcoat: 0.6 });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(0.128, 32, 20, 0, Math.PI * 2, 0, Math.PI * 0.56), hatMat);
  dome.scale.set(0.98, 1.0, 1.1);
  g.add(dome);

  const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.132, 0.012, 32), hatMat);
  brim.scale.set(1.0, 1, 1.24);
  brim.position.set(0, 0.005, 0.018);
  g.add(brim);

  const ridge = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.024, 0.19), hatMat);
  ridge.position.set(0, 0.112, 0);
  g.add(ridge);
  return shadowAll(g);
}

export function ideaLightbulb() {
  const M = materials();
  const g = new THREE.Group();

  const glassMat = new THREE.MeshPhysicalMaterial({
    color: 0xfff3b0,
    emissive: 0xffd147,
    emissiveIntensity: 1.3,
    roughness: 0.15,
    transparent: true,
    opacity: 0.92,
  });

  const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.085, 28, 20), glassMat);
  bulb.position.y = 0.1;
  g.add(bulb);

  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.048, 0.036, 0.06, 20), glassMat);
  neck.position.y = 0.02;
  g.add(neck);

  const base = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.032, 0.05, 20), M.rivet);
  base.position.y = -0.035;
  g.add(base);

  const halo = glowSprite(0xffdf6b, 0.48);
  halo.position.y = 0.1;
  g.add(halo);

  g.setGlow = (v) => {
    const k = Math.max(0, Math.min(1, v));
    glassMat.emissiveIntensity = 0.4 + k * 2.2;
    halo.material.opacity = k * 0.85;
    halo.scale.setScalar(0.28 + k * 0.36);
  };
  return g;
}

export function inductionCooktop() {
  const M = materials();
  const g = new THREE.Group();

  const chassis = new THREE.Mesh(
    new THREE.BoxGeometry(0.95, 0.09, 0.95),
    new THREE.MeshStandardMaterial({ color: 0x1e222b, metalness: 0.7, roughness: 0.38 })
  );
  chassis.position.y = 0.045;
  g.add(chassis);

  // Spiral copper coil inside cooktop
  const coilPts = [];
  const turns = 6.5;
  const steps = 160;
  for (let i = 0; i <= steps; i += 1) {
    const u = i / steps;
    const ang = u * turns * Math.PI * 2;
    const rad = 0.04 + u * 0.24;
    coilPts.push(new THREE.Vector3(Math.cos(ang) * rad, 0.095, Math.sin(ang) * rad));
  }
  const coilCurve = new THREE.CatmullRomCurve3(coilPts);
  const coilMat = new THREE.MeshPhysicalMaterial({
    color: 0xd97742,
    metalness: 0.95,
    roughness: 0.22,
    emissive: 0x00b4ff,
    emissiveIntensity: 0.6,
  });
  const coil = new THREE.Mesh(new THREE.TubeGeometry(coilCurve, 180, 0.011, 10, false), coilMat);
  g.add(coil);

  const coilGlow = glowSprite(0x38bdf8, 0.85);
  coilGlow.position.set(0, 0.11, 0);
  g.add(coilGlow);

  // Sliding / cutaway black ceramic glass top
  const glassMat = new THREE.MeshPhysicalMaterial({
    color: 0x0b0e14,
    roughness: 0.08,
    metalness: 0.2,
    clearcoat: 1.0,
    transparent: true,
    opacity: 0.92,
  });
  const glassTop = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.022, 0.92), glassMat);
  glassTop.position.set(0, 0.112, 0);
  g.add(glassTop);

  const zoneRing = new THREE.Mesh(
    new THREE.RingGeometry(0.27, 0.285, 48),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide })
  );
  zoneRing.rotation.x = -Math.PI / 2;
  zoneRing.position.y = 0.125;
  glassTop.add(zoneRing);

  g.setCutaway = (cut) => {
    const k = Math.max(0, Math.min(1, cut));
    glassTop.position.x = k * 0.56;
    glassTop.position.y = 0.112 + k * 0.06;
    glassMat.opacity = 0.92 - k * 0.45;
  };

  g.setCoilPulse = (pulse) => {
    coilMat.emissiveIntensity = 0.5 + pulse * 2.2;
    coilGlow.material.opacity = 0.3 + pulse * 0.55;
  };

  // Suppress unused warning
  void M;
  return shadowAll(g);
}

export function counterPanel3D() {
  const canvas = document.createElement('canvas');
  canvas.width = 768;
  canvas.height = 320;
  const ctx = canvas.getContext('2d');
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;

  const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(0.92, 0.38), mat);

  mesh.setValue = (val, subtitle = 'TIMES / SECOND') => {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    // Pill dark backing
    ctx.fillStyle = 'rgba(8, 16, 32, 0.86)';
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.95)';
    ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.roundRect(14, 14, canvas.width - 28, canvas.height - 28, 32);
    ctx.fill();
    ctx.stroke();

    ctx.textAlign = 'center';
    ctx.fillStyle = '#38bdf8';
    ctx.font = '900 112px Arial, sans-serif';
    ctx.fillText(Math.round(val).toLocaleString('en-US'), canvas.width / 2, 155);

    ctx.fillStyle = '#ffffff';
    ctx.font = '800 44px Arial, sans-serif';
    ctx.fillText(subtitle, canvas.width / 2, 248);

    tex.needsUpdate = true;
  };

  mesh.setValue(0);
  return mesh;
}

export function heatParticles(count = 45, seed = 42) {
  const r = rng(seed);
  const g = new THREE.Group();
  const items = [];
  const matBase = new THREE.MeshBasicMaterial({
    color: 0xff9248,
    transparent: true,
    opacity: 0.85,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    toneMapped: false,
  });

  for (let i = 0; i < count; i += 1) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(0.012, 8, 8), matBase.clone());
    g.add(m);
    items.push({
      mesh: m,
      ang: r() * Math.PI * 2,
      rad: 0.04 + r() * 0.24,
      speed: 0.6 + r() * 0.8,
      phase: r(),
    });
  }

  g.update = (t) => {
    for (const it of items) {
      const p = (t * it.speed + it.phase) % 1;
      it.mesh.position.set(
        Math.cos(it.ang + p * 2.5) * it.rad,
        0.04 + p * 0.42,
        Math.sin(it.ang + p * 2.5) * it.rad
      );
      const a = Math.sin(p * Math.PI);
      it.mesh.material.opacity = a * 0.85;
      it.mesh.scale.setScalar(0.6 + a * 0.7);
    }
  };
  return g;
}
