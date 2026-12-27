/* Moteur du personnage animé (SVG, vue de profil, il regarde vers la droite).
   Chaque exercice = quelques positions clés (angles des membres) ; on interpole entre elles.
   Angles en degrés, mesurés depuis « vers le bas », dans le sens horaire : 0 = bas, 90 = droite (devant), 180 = haut, -90 = gauche (derrière).
   Personnage entièrement dessiné ici : aucun droit d'auteur, aucune image externe. */

const LEN = { torso: 36, ua: 24, fa: 22, th: 34, sh: 33, ft: 11, head: 9 };
export const VIEW = { w: 200, h: 150, floor: 134 };

const BASE = { t: 180, ua: 0, fa: 0, ta: 0, sa: 0, fo: 90, dy: 0 };
const FAR = ["ua", "fa", "ta", "sa", "fo"];

const COLORS = {
  skin: "#F3C7A5", skinFar: "#DDAA86", shirt: "#10A07A", shirtFar: "#0B7A5E", shorts: "#24305E", shortsFar: "#18214A",
  shoe: "#F8FAFC", shoeFar: "#B9C4D3", hair: "#2A2437", band: "#FF7A59", weight: "#334155",
  mat: "#BFE8DA", floor: "#CBD5E1", prop: "#94A3B8", propDark: "#64748B",
};

const rad = (a) => (a * Math.PI) / 180;
const vec = (a, l) => [Math.sin(rad(a)) * l, Math.cos(rad(a)) * l];
const add = (p, v) => [p[0] + v[0], p[1] + v[1]];
const f1 = (n) => Math.round(n * 10) / 10;

/** Un exercice : frames (positions clés, valeurs qui remplacent BASE), props, mode de contact avec le sol. */
const M = (frames, o = {}) => ({ frames, ground: "feet", seg: 1.0, ...o });
const mirror = (f) => {
  const g = { ...f };
  for (const k of FAR) { g[k] = f[k + "2"] ?? f[k]; g[k + "2"] = f[k]; }
  return g;
};

export const MOTION_DEFS = {
  pushup: M([{ t: 113, ta: -67, sa: -67, fo: 10 }, { t: 96, ta: -84, sa: -84, fo: 10, ua: -105 }], { ground: "hands", mat: true }),
  pike: M([{ t: 62, ta: -18, sa: -18, fo: 10 }, { t: 43, ta: -18, sa: -18, fo: 10, ua: -45, fa: 40 }], { ground: "hands", mat: true }),
  dips: M([{ t: 180, ta: 49, sa: 49, ua: -4, fa: -4, fo: 90 }, { t: 180, ta: 62, sa: 62, ua: -75, fa: 8, fo: 90 }], { ground: "hands", props: ["chair"], chairH: 34 }),
  squat: M([{ ua: 90, fa: 90 }, { t: 150, ta: 75, sa: -10, ua: 90, fa: 90 }]),
  wallsit: M([{ t: 180, ta: 90, sa: 0, ua: 8, fa: 40 }, { t: 178, ta: 90, sa: 0, ua: 8, fa: 40 }], { props: ["wall"], seg: 1.6 }),
  lunge: M([{ ua: 6, fa: 10 }, { ta: 80, sa: 0, ta2: -15, sa2: -80, fo2: 150, ua: 6, fa: 10 }, { ua: 6, fa: 10 }, { ta: 80, sa: 0, ta2: -15, sa2: -80, fo2: 150, ua: 6, fa: 10 }], { seg: 0.9 }),
  bridge: M([{ t: -90, ta: 135, sa: 43, ua: 90, fa: 90 }, { t: -67, ta: 113, sa: 34, ua: 90, fa: 90 }], { ground: "feet", mat: true }),
  calf: M([{ ua: 4, fa: 4 }, { ua: 4, fa: 4, fo: 140, dy: 0 }], { seg: 0.8 }),
  plank: M([{ t: 101, ta: -79, sa: -79, fo: 10, ua: 0, fa: 90 }, { t: 100, ta: -80, sa: -80, fo: 10, ua: 0, fa: 90 }], { ground: "hands", mat: true, seg: 1.5 }),
  sideplank: M([{ t: 101, ta: -79, sa: -79, fo: 10, ua: 0, fa: 90, ua2: 180, fa2: 180 }, { t: 98, ta: -82, sa: -82, fo: 10, ua: 0, fa: 90, ua2: 180, fa2: 180 }], { ground: "hands", mat: true, seg: 1.5 }),
  deadbug: M([{ t: -90, ua: 180, fa: 180, ta: 180, sa: 90, ta2: 180, sa2: 90 }, { t: -90, ua: -90, fa: -90, ua2: 180, fa2: 180, ta: 180, sa: 90, ta2: 100, sa2: 100 }, { t: -90, ua: 180, fa: 180, ta: 180, sa: 90, ta2: 180, sa2: 90 }, { t: -90, ua2: -90, fa2: -90, ua: 180, fa: 180, ta2: 180, sa2: 90, ta: 100, sa: 100 }], { ground: "hip", mat: true, seg: 0.9 }),
  birddog: M([{ t: 109, ta: 0, sa: -90, ua: 0, fa: 0, fo: 10 }, { t: 109, ta: 0, sa: -90, ua: 90, fa: 90, ua2: 0, fa2: 0, ta2: -90, sa2: -90, fo2: 10, fo: 10 }], { ground: "hands", mat: true, seg: 1.2 }),
  superman: M([{ t: 90, ta: -90, sa: -90, ua: 90, fa: 90, fo: 0 }, { t: 104, ta: -104, sa: -104, ua: 106, fa: 106, fo: 0 }], { ground: "hip", mat: true, seg: 1.2 }),
  crunch: M([{ t: -90, ta: 135, sa: 43, ua: -160, fa: -26 }, { t: -130, ta: 135, sa: 43, ua: -200, fa: -66 }], { ground: "feet", mat: true }),
  russian: M([{ t: 215, ta: 125, sa: 75, ua: 75, fa: 95 }, { t: 215, ta: 125, sa: 75, ua: 40, fa: 112 }], { ground: "hip", mat: true, db: true, seg: 0.8 }),
  climber: M([{ t: 113, ta: -66, sa: -66, fo: 10, ta2: 80, sa2: -70, fo2: 30, ua: 0, fa: 0 }, { t: 113, ta: 80, sa: -70, fo: 30, ta2: -66, sa2: -66, fo2: 10, ua: 0, fa: 0 }], { ground: "hands", mat: true, seg: 0.45, flow: true }),
  row: M([{ t: 130, ta: 20, sa: -12, ua: 0, fa: 0 }, { t: 130, ta: 20, sa: -12, ua: -110, fa: 0 }], { db: true }),
  curl: M([{ ua: 2, fa: 4 }, { ua: 2, fa: 160 }], { db: true }),
  press: M([{ ua: 30, fa: 175 }, { ua: 170, fa: 176 }], { db: true }),
  lateral: M([{ ua: 4, fa: 6 }, { ua: 86, fa: 90 }], { db: true }),
  benchpress: M([{ t: -90, ta: 95, sa: 5, ua: 165, fa: 175 }, { t: -90, ta: 95, sa: 5, ua: 50, fa: 185 }], { db: true, props: ["bench"], ground: "feet" }),
  tricepsext: M([{ ua: 180, fa: -12 }, { ua: 180, fa: 180 }], { db: true }),
  pulldown: M([{ t: 180, ta: 90, sa: 0, ua: 172, fa: 175 }, { t: 180, ta: 90, sa: 0, ua: 20, fa: 165 }], { props: ["seat"], ground: "feet" }),
  hinge: M([{ ua: 0, fa: 0 }, { t: 105, ta: 20, sa: -10, ua: 0, fa: 0 }], { db: true }),
  legext: M([{ t: 172, ta: 90, sa: 0, ua: 20, fa: 70 }, { t: 172, ta: 90, sa: 88, ua: 20, fa: 70 }], { props: ["seat"], ground: "first", groundFirst: "feet" }),
  legcurl: M([{ t: 90, ta: -90, sa: -90, ua: 90, fa: 90, fo: 0 }, { t: 90, ta: -90, sa: -172, ua: 90, fa: 90, fo: 0 }], { ground: "first", groundFirst: "hip", mat: true }),
  run: M(runFrames(), { seg: 0.28, flow: true }),
  walk: M(walkFrames(), { seg: 0.5, flow: true }),
  rope: M([{ ua: 40, fa: 82 }, { ua: 40, fa: 82, ta: 10, sa: -16, fo: 130, dy: -12 }], { ground: "first", groundFirst: "feet", seg: 0.32, flow: true }),
  bike: M(bikeFrames(), { seg: 0.3, flow: true, props: ["bike"], ground: "hipfix", hipH: 70 }),
  jacks: M([{ ua: 4, fa: 4 }, { ua: 170, fa: 172, ta: 24, sa: 24, ta2: -24, sa2: -24, fo2: 90, dy: -8 }], { ground: "first", groundFirst: "feet", seg: 0.4, flow: true }),
  stretch: M([{ t: 180, ta: 90, sa: 90, ua: 10, fa: 10, fo: 170 }, { t: 118, ta: 90, sa: 90, ua: 100, fa: 100, fo: 170 }], { ground: "hip", mat: true, seg: 1.6 }),
};

function runFrames() {
  const a = { t: 170, ta: 70, sa: -20, fo: 60, ta2: -35, sa2: -45, fo2: 10, ua: -45, fa: 45, ua2: 45, fa2: 135 };
  const b = { t: 170, ta: 18, sa: -100, fo: 40, ta2: 0, sa2: 0, fo2: 90, ua: 0, fa: 90, ua2: 0, fa2: 90 };
  return [a, b, mirror(a), mirror(b)];
}
function walkFrames() {
  const a = { t: 178, ta: 25, sa: 12, fo: 75, ta2: -20, sa2: -28, fo2: 20, ua: -25, fa: -5, ua2: 25, fa2: 40 };
  const b = { t: 178, ta: 4, sa: 0, fo: 90, ta2: 0, sa2: -6, fo2: 90, ua: 0, fa: 6, ua2: 0, fa2: 12 };
  return [a, b, mirror(a), mirror(b)];
}
function bikeFrames() {
  const a = { t: 140, ta: 30, sa: 5, fo: 100, ta2: 88, sa2: -50, fo2: 70, ua: 60, fa: 100 };
  const b = { t: 140, ta: 60, sa: -30, fo: 100, ta2: 62, sa2: -10, fo2: 80, ua: 60, fa: 100 };
  return [a, b, mirror(a), mirror(b)];
}

const merge = (frame) => {
  const f = { ...BASE, ...frame };
  for (const k of FAR) if (f[k + "2"] === undefined) f[k + "2"] = f[k];
  return f;
};

/** Calcule les points (coordonnées relatives à la hanche en 0,0) d'une position. */
function solve(p) {
  const hip = [0, 0];
  const neck = add(hip, vec(p.t, LEN.torso));
  const sh = add(hip, vec(p.t, LEN.torso - 3));
  const head = add(neck, vec(p.t, LEN.head + 3));
  const limb = (ua, fa, ta, sa, fo, shoulder, dx) => {
    const elb = add(shoulder, vec(ua, LEN.ua));
    const hand = add(elb, vec(fa, LEN.fa));
    const knee = add(hip, vec(ta, LEN.th));
    const ank = add(knee, vec(sa, LEN.sh));
    const toe = add(ank, vec(fo, LEN.ft));
    const heel = add(ank, vec(fo, -2.5));
    const sh2 = [shoulder[0] + dx, shoulder[1]];
    const sft = (q) => [q[0] + dx, q[1]];
    return { sh: sh2, elb: sft(elb), hand: sft(hand), hip: [dx, 0], knee: sft(knee), ank: sft(ank), toe: sft(toe), heel: sft(heel) };
  };
  return {
    p, hip, neck, head, near: limb(p.ua, p.fa, p.ta, p.sa, p.fo, sh, 0), far: limb(p.ua2, p.fa2, p.ta2, p.sa2, p.fo2, sh, 3),
  };
}

const maxY = (pts) => Math.max(...pts.map((q) => q[1]));
function contactBottom(s, mode) {
  const { near, far } = s;
  if (mode === "hands") return maxY([near.hand, far.hand]) + 3.6;
  if (mode === "hip") return s.hip[1] + 9;
  return maxY([near.toe, near.heel, far.toe, far.heel]) + 3.5;
}

const lerp = (a, b, u) => a + (b - a) * u;
function pose(def, frames, time) {
  const n = frames.length;
  const x = (((time / def.seg) % n) + n) % n;
  const i = Math.floor(x), j = (i + 1) % n;
  let u = x - i;
  if (!def.flow) u = Math.min(1, Math.max(0, (u - 0.12) / 0.76));
  u = def.flow ? u : (1 - Math.cos(Math.PI * u)) / 2;
  const out = {};
  for (const k of Object.keys(frames[0])) out[k] = lerp(frames[i][k], frames[j][k], u);
  return out;
}

/** Prépare un exercice (calcul unique) : décalage horizontal pour centrer le personnage. */
const cache = {};
export function prepare(motion) {
  const key = MOTION_DEFS[motion] ? motion : "stand";
  if (cache[key]) return cache[key];
  const def = MOTION_DEFS[key] || M([{}]);
  const frames = def.frames.map(merge);
  const first = contactBottom(solve(frames[0]), def.groundFirst || def.ground);
  const prep = { key, def, frames, first, dx: 0 };
  // décalage horizontal fixe : centre moyen des positions clés
  let sum = 0;
  frames.forEach((f, i) => {
    const s = solve(f);
    const pts = [s.neck, s.head, s.near.hand, s.near.toe, s.near.heel, s.far.toe, s.near.knee, s.hip];
    const xs = pts.map((q) => q[0]);
    sum += (Math.min(...xs) + Math.max(...xs)) / 2;
  });
  prep.dx = 100 - sum / frames.length;
  cache[key] = prep;
  return prep;
}

const ln = (a, b, w, c) => `<line x1="${f1(a[0])}" y1="${f1(a[1])}" x2="${f1(b[0])}" y2="${f1(b[1])}" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`;
const dot = (a, r, c) => `<circle cx="${f1(a[0])}" cy="${f1(a[1])}" r="${r}" fill="${c}"/>`;

function drawLimbs(L, p, far, k) {
  const C = COLORS;
  const sk = far ? C.skinFar : C.skin, sr = far ? C.shirtFar : C.shirt, sh = far ? C.shortsFar : C.shorts, so = far ? C.shoeFar : C.shoe;
  const [ua, fa] = far ? [p.ua2, p.fa2] : [p.ua, p.fa];
  void ua; void fa;
  return [
    ln(L.hip, L.knee, 11, sh), ln(L.knee, L.ank, 8, sk), dot(L.knee, 4.2, sk), ln(L.heel, L.toe, 7, so),
    ln(L.sh, L.elb, 8, sr), ln(L.elb, L.hand, 6.5, sk), dot(L.hand, 3.6, sk),
  ].join("");
}

function dumbbell(L, fa) {
  const d = vec(fa + 90, 8);
  const a = [L.hand[0] - d[0], L.hand[1] - d[1]], b = [L.hand[0] + d[0], L.hand[1] + d[1]];
  return ln(a, b, 3, COLORS.weight) + dot(a, 4.3, COLORS.weight) + dot(b, 4.3, COLORS.weight);
}

/** Dessin SVG (contenu interne) d'un exercice à l'instant `time` (secondes). */
export function figureSvg(motion, time = 0) {
  const prep = prepare(motion);
  const { def, frames } = prep;
  const p = pose(def, frames, time);
  const s = solve(p);
  const bottom = def.ground === "first" ? prep.first : def.ground === "hipfix" ? null : contactBottom(s, def.ground);
  let oy;
  if (def.ground === "hipfix") oy = VIEW.floor - def.hipH;
  else oy = VIEW.floor - bottom + (def.ground === "first" ? p.dy : 0) + (def.ground === "first" ? 0 : 0);
  if (def.ground === "hands" && def.props && def.props.includes("chair")) oy = VIEW.floor - def.chairH - (s.near.hand[1] + 3.6);
  const ox = prep.dx;
  const T = (q) => [q[0] + ox, q[1] + oy];
  const mv = (L) => Object.fromEntries(Object.entries(L).map(([k, v]) => [k, T(v)]));
  const near = mv(s.near), far = mv(s.far), hip = T(s.hip), neck = T(s.neck), head = T(s.head);
  const C = COLORS;
  const out = [];
  // sol
  out.push(`<ellipse cx="${f1(hip[0])}" cy="${VIEW.floor + 2}" rx="46" ry="3.5" fill="#0F172A" opacity=".08"/>`);
  if (def.mat) out.push(`<rect x="22" y="${VIEW.floor}" width="156" height="5" rx="2.5" fill="${C.mat}"/>`);
  else out.push(`<line x1="18" y1="${VIEW.floor + 1}" x2="182" y2="${VIEW.floor + 1}" stroke="${C.floor}" stroke-width="2" stroke-linecap="round"/>`);
  // accessoires derrière
  for (const pr of def.props || []) {
    if (pr === "wall") out.push(`<rect x="${f1(hip[0] - 21)}" y="14" width="7" height="${VIEW.floor - 14}" rx="2" fill="${C.floor}"/>`);
    if (pr === "bench") {
      const top = hip[1] + 9;
      out.push(`<rect x="${f1(hip[0] - 50)}" y="${f1(top)}" width="68" height="6" rx="3" fill="${C.prop}"/>`);
      out.push(ln([hip[0] - 40, top + 4], [hip[0] - 40, VIEW.floor], 4, C.propDark), ln([hip[0] + 8, top + 4], [hip[0] + 8, VIEW.floor], 4, C.propDark));
    }
    if (pr === "seat") {
      const top = hip[1] + 9;
      out.push(`<rect x="${f1(hip[0] - 16)}" y="${f1(top)}" width="34" height="6" rx="3" fill="${C.prop}"/>`);
      out.push(ln([hip[0], top + 4], [hip[0], VIEW.floor], 5, C.propDark), `<rect x="${f1(hip[0] - 20)}" y="${f1(top - 52)}" width="5" height="54" rx="2.5" fill="${C.prop}"/>`);
    }
    if (pr === "chair") {
      const top = near.hand[1] + 4;
      out.push(`<rect x="${f1(near.hand[0] - 16)}" y="${f1(top)}" width="30" height="5" rx="2.5" fill="${C.prop}"/>`);
      out.push(ln([near.hand[0] - 12, top + 3], [near.hand[0] - 12, VIEW.floor], 4, C.propDark), ln([near.hand[0] + 10, top + 3], [near.hand[0] + 10, VIEW.floor], 4, C.propDark));
      out.push(ln([near.hand[0] - 13, top], [near.hand[0] - 13, top - 38], 4, C.propDark));
    }
    if (pr === "bike") {
      const hx = hip[0], gy = VIEW.floor;
      const rear = [hx - 36, gy - 22], front = [hx + 40, gy - 22];
      out.push(`<circle cx="${rear[0]}" cy="${rear[1]}" r="21" fill="none" stroke="${C.propDark}" stroke-width="3"/><circle cx="${front[0]}" cy="${front[1]}" r="21" fill="none" stroke="${C.propDark}" stroke-width="3"/>`);
      out.push(ln(rear, [hx + 2, hip[1] + 12], 3, C.prop), ln([hx + 2, hip[1] + 12], [hx + 28, gy - 48], 3, C.prop), ln([hx + 28, gy - 48], front, 3, C.prop), ln([hx + 28, gy - 48], [hx + 34, gy - 56], 3, C.prop), ln([hx - 8, hip[1] + 9], [hx + 8, hip[1] + 9], 5, C.propDark));
    }
  }
  // membres éloignés, tronc, membres proches, tête
  out.push(drawLimbs(far, p, true));
  if (def.db) out.push(dumbbell(far, p.fa2));
  out.push(ln(hip, neck, 17, C.shirt), dot(hip, 9, C.shorts), dot(neck, 5, C.skin));
  out.push(drawLimbs(near, p, false));
  if (def.db) out.push(dumbbell(near, p.fa));
  const rot = 180 - p.t;
  out.push(
    `<g transform="translate(${f1(head[0])} ${f1(head[1])}) rotate(${f1(rot)})">` +
      `<circle r="9" fill="${C.skin}"/>` +
      `<path d="M -9.2 2 A 9.2 9.2 0 0 1 6.4 -6.6 L 0.5 0 Z" fill="${C.hair}"/><circle cx="-9.5" cy="-1" r="3.6" fill="${C.hair}"/>` +
      `<path d="M -8.6 -3.2 Q 0 -6.2 8.8 -2.8" fill="none" stroke="${C.band}" stroke-width="2.6" stroke-linecap="round"/>` +
      `<circle cx="4.2" cy="0.6" r="1.2" fill="#1F2937"/><path d="M 3 4 Q 5.2 5.6 7.4 3.4" fill="none" stroke="#B45F4B" stroke-width="1.1" stroke-linecap="round"/>` +
    `</g>`
  );
  return out.join("");
}

export const CYCLE = (motion) => {
  const prep = prepare(motion);
  return prep.def.seg * prep.frames.length;
};
