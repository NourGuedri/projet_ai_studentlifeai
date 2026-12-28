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
  st_shoulder: M([{ ua: 0, fa: 0 }, { ua: 90, fa: 90 }, { ua: 180, fa: 180 }, { ua: 270, fa: 270 }], { seg: 0.7, flow: true, wrap: ["ua", "fa", "ua2", "fa2"] }),
  st_quad: M([{ t: 180, ta: 4, sa: -160, fo: -90, ua: -10, fa: -18, ua2: 80, fa2: 80, ta2: 0, sa2: 0, fo2: 90 }, { t: 176, ta: 4, sa: -160, fo: -90, ua: -10, fa: -18, ua2: 80, fa2: 80, ta2: 0, sa2: 0, fo2: 90 }], { seg: 1.5 }),
  st_catcow: M([{ t: 100, ta: 0, sa: -90, fo: 10, ua: 0, fa: 0 }, { t: 124, ta: 0, sa: -90, fo: 10, ua: 0, fa: 0 }], { ground: "hands", mat: true, seg: 1.4 }),
  st_child: M([{ t: 112, ta: 80, sa: -90, fo: 0, ua: 90, fa: 90 }, { t: 78, ta: 80, sa: -90, fo: 0, ua: 96, fa: 96 }], { ground: "feet", mat: true, seg: 1.8 }),
  st_hip: M([{ t: 180, ta: 80, sa: 0, ta2: -15, sa2: -80, fo2: 150, ua: 170, fa: 172 }, { t: 172, ta: 84, sa: 0, ta2: -15, sa2: -80, fo2: 150, ua: 160, fa: 165 }], { seg: 1.6 }),
  st_twist: M([{ t: -90, ta: 135, sa: 43, ua: -100, fa: -100 }, { t: -90, ta: 112, sa: 72, ua: -100, fa: -100 }], { ground: "feet", mat: true, seg: 1.8 }),
  st_calf: M([{ t: 150, ta: 50, sa: -10, ta2: -35, sa2: -35, fo2: 90, ua: 95, fa: 95 }, { t: 140, ta: 60, sa: -10, ta2: -42, sa2: -42, fo2: 90, ua: 95, fa: 95 }], { props: ["wallR"], seg: 1.5 }),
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
  const wrap = def.wrap && i === n - 1;
  for (const k of Object.keys(frames[0])) out[k] = lerp(frames[i][k], frames[j][k] + (wrap && def.wrap.includes(k) ? 360 : 0), u);
  return out;
}

/** Prépare un exercice (calcul unique) : décalage horizontal pour centrer le personnage. */
const cache = {};
export function prepare(motion, exKey) {
  const base = MOTION_DEFS[motion] ? motion : "stand";
  const variant = (exKey && VARIANTS[exKey]) || null;
  const key = variant ? `${base}|${exKey}` : base;
  if (cache[key]) return cache[key];
  const def = { ...(MOTION_DEFS[base] || M([{}])), ...(variant ? { ...variant, frames: variant.frames || (MOTION_DEFS[base] || M([{}])).frames } : {}) };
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


/* ------------------------------------------------------------------ appareils de salle : variantes par exercice */
export const VARIANTS = {
  dev_couche: { props: ["bench", "racks"], plates: "hand", db: false },
  dev_incline: { props: ["incline"], frames: [{ t: -120, ta: 95, sa: 5, ua: 165, fa: 175 }, { t: -120, ta: 95, sa: 5, ua: 50, fa: 185 }] },
  pec_deck: { props: ["seat", "pecpads"], db: false, frames: [{ t: 176, ta: 90, sa: 0, ua: 60, fa: 110 }, { t: 176, ta: 90, sa: 0, ua: 88, fa: 92 }], ground: "feet" },
  squat_barre: { props: ["racks"], plates: "neck", frames: [{ ua: 150, fa: -40 }, { t: 150, ta: 75, sa: -10, ua: 150, fa: -40 }] },
  presse: { props: ["legpress"], ground: "first", groundFirst: "hip", frames: [{ t: -128, ta: 128, sa: 128, ua: 70, fa: 70 }, { t: -128, ta: 160, sa: 52, ua: 70, fa: 70 }] },
  hip_thrust: { props: ["hipbench"], plates: "hip", ground: "feet", frames: [{ t: -136, ta: 125, sa: 45, ua: 44, fa: 44 }, { t: -93, ta: 96, sa: 3, ua: 90, fa: 90 }] },
  hip_thrust_barre: { props: ["hipbench"], plates: "hip", big: true, ground: "feet", frames: [{ t: -136, ta: 125, sa: 45, ua: 44, fa: 44 }, { t: -93, ta: 96, sa: 3, ua: 90, fa: 90 }] },
  tirage_vertical: { props: ["pulldownmachine"], db: false, frames: [{ t: 180, ta: 90, sa: 0, ua: 172, fa: 175 }, { t: 180, ta: 90, sa: 0, ua: 20, fa: 165 }], ground: "feet" },
  rowing_poulie: { props: ["lowcable"], db: false, ground: "feet", frames: [{ t: 176, ta: 80, sa: 12, ua: 90, fa: 90 }, { t: 172, ta: 80, sa: 12, ua: -20, fa: 78 }] },
  rowing_machine: { props: ["seat", "chestpad"], db: false, ground: "feet", frames: [{ t: 170, ta: 90, sa: 0, ua: 88, fa: 88 }, { t: 170, ta: 90, sa: 0, ua: -30, fa: 70 }] },
  triceps_poulie: { props: ["highcable"], db: false, frames: [{ ua: 10, fa: 112 }, { ua: 6, fa: 8 }] },
  curl_poulie: { props: ["lowstand"], db: false, frames: [{ ua: 2, fa: 4 }, { ua: 2, fa: 160 }] },
  face_pull: { props: ["midcable"], db: false, frames: [{ ua: 86, fa: 86 }, { ua: 35, fa: 184 }] },
  crunch_poulie: { props: ["highcable2"], ground: "feet", frames: [{ t: 172, ta: 0, sa: -90, fo: 0, ua: 150, fa: 20 }, { t: 118, ta: 0, sa: -90, fo: 0, ua: 150, fa: 20 }] },
  dev_epaules_m: { props: ["seat"], db: false, ground: "feet", frames: [{ t: 178, ta: 90, sa: 0, ua: 30, fa: 175 }, { t: 178, ta: 90, sa: 0, ua: 170, fa: 176 }] },
  mollets_machine: { props: ["calfmachine"] },
  leg_ext: { props: ["seat", "roller"] },
  leg_curl: { props: ["padbench", "roller"] },
  bulgare: { props: ["chairback"], frames: [{ ua: 6, fa: 10 }, { ta: 80, sa: 0, ta2: -25, sa2: -150, fo2: -90, ua: 6, fa: 10 }] },
  montees_banc: { props: ["stepbox"], frames: [{ ua: 6, fa: 10 }, { ta: 80, sa: 0, ta2: -15, sa2: -80, fo2: 150, ua: 6, fa: 10 }] },
  treadmill: { props: ["treadmill"] },
};

/* ------------------------------------------------------------------ dessin v2 : corps plus réaliste, tenue sport */
const WHO = {
  salma: { skin: ["#F4C7A4", "#DDA47E"], skinFar: ["#D9A47F", "#BE8963"], top: ["#FB7185", "#E11D48"], topFar: ["#E0516A", "#B3123C"], bottom: ["#3B3F66", "#1E2140"], bottomFar: ["#2C3052", "#161933"], hair: "#2B1B17", band: "#FACC15", long: true, topShort: true },
  karim: { skin: ["#DFAA82", "#C48860"], skinFar: ["#C48A63", "#A8704A"], top: ["#3B82F6", "#1D4ED8"], topFar: ["#2C66C9", "#163B9E"], bottom: ["#1F2937", "#0B1220"], bottomFar: ["#161E2B", "#070C16"], hair: "#1C1917", band: "#FACC15", long: false, topShort: false },
};
const SHOE = ["#FFFFFF", "#CBD5E1"];
const SOLE = "#1E293B";
const GRAD_KEYS = ["skin", "skinFar", "top", "topFar", "bottom", "bottomFar"];

/** Définitions de dégradés à mettre dans le <defs> du svg (une fois par personnage). */
export function figureDefs(who = "salma") {
  const W = WHO[who] || WHO.salma;
  const grad = (id, [a, b]) => `<linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
  return GRAD_KEYS.map((k) => grad(`g-${who}-${k}`, W[k])).join("") + grad(`g-${who}-shoe`, SHOE);
}

const P = (q) => `${f1(q[0])} ${f1(q[1])}`;
/** Membre effilé : capsule de rayon ra (en a) à rb (en b). */
function cap(a, b, ra, rb, fill, extra = "") {
  const dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1;
  const nx = -dy / d, ny = dx / d;
  const p1 = [a[0] + nx * ra, a[1] + ny * ra], p2 = [b[0] + nx * rb, b[1] + ny * rb];
  const p3 = [b[0] - nx * rb, b[1] - ny * rb], p4 = [a[0] - nx * ra, a[1] - ny * ra];
  return `<path d="M ${P(p1)} L ${P(p2)} A ${rb} ${rb} 0 0 0 ${P(p3)} L ${P(p4)} A ${ra} ${ra} 0 0 0 ${P(p1)} Z" fill="${fill}" ${extra}/>`;
}
const lerp2 = (a, b, u) => [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
const ln = (a, b, w, c, extra = "") => `<line x1="${f1(a[0])}" y1="${f1(a[1])}" x2="${f1(b[0])}" y2="${f1(b[1])}" stroke="${c}" stroke-width="${w}" stroke-linecap="round" ${extra}/>`;
const dot = (a, r, c, extra = "") => `<circle cx="${f1(a[0])}" cy="${f1(a[1])}" r="${r}" fill="${c}" ${extra}/>`;

function drawLimbs(L, who, far) {
  const W = WHO[who] || WHO.salma;
  const g = (k) => `url(#g-${who}-${far ? k + "Far" : k})`;
  const skin = g("skin"), top = g("top"), bottom = g("bottom");
  const parts = [];
  // jambe : legging long (femme) ou short (homme) puis mollet nu
  if (W.long) {
    parts.push(cap(L.hip, L.knee, 7.2, 5.6, bottom), cap(L.knee, L.ank, 5.4, 3.8, bottom));
  } else {
    const mid = lerp2(L.hip, L.knee, 0.62);
    parts.push(cap(L.hip, L.knee, 7.6, 5.6, skin), cap(L.hip, mid, 8.2, 6.8, bottom), cap(L.knee, L.ank, 5.2, 3.7, skin));
  }
  // chaussure
  parts.push(cap(L.heel, L.toe, 3.9, 3.2, `url(#g-${who}-shoe)`, far ? 'opacity=".8"' : ""), ln([L.heel[0], L.heel[1] + 0], L.toe, 1.2, SOLE, 'opacity=".0"'));
  // bras
  parts.push(cap(L.sh, L.elb, 4.9, 3.9, skin), cap(L.elb, L.hand, 3.8, 3, skin), dot(L.hand, 3.3, skin));
  // bretelle / manche courte
  parts.push(cap(L.sh, lerp2(L.sh, L.elb, 0.35), 5.3, 5, top));
  void W;
  return parts.join("");
}

function plate(c, r, big) {
  const R = big ? r + 3 : r;
  return `<circle cx="${f1(c[0])}" cy="${f1(c[1])}" r="${R}" fill="#1E293B"/><circle cx="${f1(c[0])}" cy="${f1(c[1])}" r="${R - 3.2}" fill="none" stroke="#475569" stroke-width="1.4"/><circle cx="${f1(c[0])}" cy="${f1(c[1])}" r="2" fill="#94A3B8"/>`;
}

function dumbbell(L, fa) {
  const d = vec(fa + 90, 8);
  const a = [L.hand[0] - d[0], L.hand[1] - d[1]], b = [L.hand[0] + d[0], L.hand[1] + d[1]];
  return ln(a, b, 3, COLORS.weight) + dot(a, 4.3, COLORS.weight) + dot(b, 4.3, COLORS.weight);
}

/** Dessin SVG (contenu interne) d'un exercice à l'instant `time` (secondes). */
export function figureSvg(motion, time = 0, opts = {}) {
  const who = opts.who || "salma";
  const W = WHO[who] || WHO.salma;
  const prep = prepare(motion, opts.exKey);
  const { def, frames } = prep;
  const p = pose(def, frames, time);
  const s = solve(p);
  const bottom = def.ground === "first" ? prep.first : def.ground === "hipfix" ? null : contactBottom(s, def.ground);
  let oy;
  if (def.ground === "hipfix") oy = VIEW.floor - def.hipH;
  else oy = VIEW.floor - bottom + (def.ground === "first" ? p.dy : 0);
  if (def.ground === "hands" && def.props && def.props.includes("chair")) oy = VIEW.floor - def.chairH - (s.near.hand[1] + 3.6);
  const ox = prep.dx;
  const T = (q) => [q[0] + ox, q[1] + oy];
  const mv = (L) => Object.fromEntries(Object.entries(L).map(([k, v]) => [k, T(v)]));
  const near = mv(s.near), far = mv(s.far), hip = T(s.hip), neck = T(s.neck), head = T(s.head);
  const C = COLORS, F = VIEW.floor;
  const out = [];
  out.push(`<ellipse cx="${f1(hip[0])}" cy="${F + 2}" rx="50" ry="3.5" fill="#0F172A" opacity=".09"/>`);
  if (def.mat) out.push(`<rect x="20" y="${F}" width="160" height="5" rx="2.5" fill="${C.mat}"/>`);
  else out.push(`<line x1="18" y1="${F + 1}" x2="182" y2="${F + 1}" stroke="${C.floor}" stroke-width="2" stroke-linecap="round"/>`);

  const post = (x, y1, y2, w = 4, c = C.propDark) => ln([x, y1], [x, y2], w, c);
  const frontProps = [];
  for (const pr of def.props || []) {
    if (pr === "wall") out.push(`<rect x="${f1(hip[0] - 21)}" y="14" width="7" height="${F - 14}" rx="2" fill="${C.floor}"/>`);
    if (pr === "wallR") out.push(`<rect x="${f1(near.hand[0] + 3)}" y="14" width="7" height="${F - 14}" rx="2" fill="${C.floor}"/>`);
    if (pr === "bench") {
      const top = hip[1] + 9;
      out.push(`<rect x="${f1(hip[0] - 50)}" y="${f1(top)}" width="68" height="7" rx="3.5" fill="${C.prop}"/>`);
      out.push(post(hip[0] - 40, top + 4, F), post(hip[0] + 8, top + 4, F));
    }
    if (pr === "racks") {
      const x = hip[0] - 58, top = Math.max(18, hip[1] - 52);
      out.push(post(x, top, F, 5), post(x + 10, top, F, 5), ln([x, top + 4], [x + 10, top + 4], 3, C.prop));
    }
    if (pr === "incline") {
      const back = [neck[0] - 6, neck[1] - 2];
      out.push(ln([hip[0] + 2, hip[1] + 9], back, 9, C.prop), `<rect x="${f1(hip[0] - 14)}" y="${f1(hip[1] + 9)}" width="34" height="6" rx="3" fill="${C.prop}"/>`, post(hip[0] + 4, hip[1] + 14, F), post(hip[0] - 24, hip[1] + 2, F));
    }
    if (pr === "seat") {
      const top = hip[1] + 9;
      out.push(`<rect x="${f1(hip[0] - 16)}" y="${f1(top)}" width="34" height="6" rx="3" fill="${C.prop}"/>`);
      out.push(post(hip[0], top + 4, F, 5), `<rect x="${f1(hip[0] - 21)}" y="${f1(top - 56)}" width="6" height="58" rx="3" fill="${C.prop}"/>`);
    }
    if (pr === "chestpad") out.push(`<rect x="${f1(neck[0] + 5)}" y="${f1(neck[1] - 6)}" width="8" height="32" rx="4" fill="${C.propDark}"/>`, post(neck[0] + 9, neck[1] + 24, F, 5));
    if (pr === "pecpads") frontProps.push(`<rect x="${f1(near.hand[0] + 1)}" y="${f1(near.hand[1] - 18)}" width="6" height="36" rx="3" fill="${C.propDark}"/>`);
    if (pr === "chair") {
      const top = near.hand[1] + 4;
      out.push(`<rect x="${f1(near.hand[0] - 16)}" y="${f1(top)}" width="30" height="5" rx="2.5" fill="${C.prop}"/>`, post(near.hand[0] - 12, top + 3, F), post(near.hand[0] + 10, top + 3, F), post(near.hand[0] - 13, top, top - 38));
    }
    if (pr === "chairback") {
      const top = far.ank[1] + 4;
      out.push(`<rect x="${f1(far.ank[0] - 16)}" y="${f1(top)}" width="28" height="5" rx="2.5" fill="${C.prop}"/>`, post(far.ank[0] - 12, top + 3, F), post(far.ank[0] + 8, top + 3, F));
    }
    if (pr === "stepbox") out.push(`<rect x="${f1(near.ank[0] - 14)}" y="${F - 24}" width="40" height="24" rx="3" fill="${C.prop}"/>`);
    if (pr === "hipbench") {
      const top = neck[1] + 4;
      out.push(`<rect x="${f1(neck[0] - 20)}" y="${f1(top)}" width="30" height="${f1(F - top)}" rx="4" fill="${C.prop}"/>`);
    }
    if (pr === "legpress") {
      const back = [neck[0] - 6, neck[1] + 2];
      out.push(ln([hip[0] + 2, hip[1] + 9], [back[0] - 4, back[1] + 4], 10, C.prop), post(hip[0] - 8, hip[1] + 12, F), post(hip[0] + 14, hip[1] + 12, F));
      const fx = near.toe[0] + 3, fy = near.toe[1];
      out.push(ln([fx + 2, fy - 18], [fx - 2, fy + 18], 8, C.propDark));
      out.push(ln([hip[0] + 6, hip[1] + 14], [fx + 40, fy - 30], 3, C.prop));
    }
    if (pr === "pulldownmachine") {
      const top = hip[1] + 9;
      out.push(`<rect x="${f1(hip[0] - 16)}" y="${f1(top)}" width="34" height="6" rx="3" fill="${C.prop}"/>`, post(hip[0], top + 4, F, 5));
      out.push(ln([hip[0] + 6, hip[1] - 14], [hip[0] + 24, hip[1] - 14], 7, C.propDark));
      const px = hip[0] + 30;
      out.push(post(hip[0] - 26, F, 6, 5), ln([hip[0] - 26, 8], [px, 8], 5, C.propDark), dot([px, 8], 4, C.prop));
      out.push(ln([px, 8], [near.hand[0], near.hand[1] - 3], 1.6, "#475569"), ln([near.hand[0] - 14, near.hand[1] - 3], [near.hand[0] + 6, near.hand[1] - 3], 3, C.weight));
    }
    if (pr === "lowcable") {
      const top = hip[1] + 9;
      out.push(`<rect x="${f1(hip[0] - 14)}" y="${f1(top)}" width="30" height="6" rx="3" fill="${C.prop}"/>`, post(hip[0], top + 4, F, 5));
      const px = near.hand[0] + 62, py = F - 10;
      out.push(post(px + 6, F, py - 22, 6), dot([px, py], 4, C.prop), ln([px, py], [near.hand[0], near.hand[1]], 1.6, "#475569"));
      out.push(ln([near.toe[0] + 3, near.toe[1] - 8], [near.toe[0] + 3, near.toe[1] + 6], 6, C.propDark));
    }
    if (pr === "highcable" || pr === "highcable2" || pr === "midcable" || pr === "lowstand") {
      const px = pr === "highcable2" ? near.hand[0] + 6 : near.hand[0] + 44;
      const py = pr === "lowstand" ? F - 8 : pr === "midcable" ? near.hand[1] - 2 : 12;
      out.push(post(px + 6, F, 8, 7), dot([px, py], 4, C.prop));
      out.push(ln([px, py], [near.hand[0], near.hand[1]], 1.6, "#475569"));
    }
    if (pr === "calfmachine") {
      out.push(`<rect x="${f1(neck[0] - 12)}" y="${f1(neck[1] - 8)}" width="24" height="7" rx="3.5" fill="${C.propDark}"/>`, post(neck[0] - 20, neck[1] - 4, F, 5), ln([neck[0] - 20, neck[1] - 4], [neck[0] - 4, neck[1] - 4], 5, C.propDark));
      out.push(`<rect x="${f1(near.ank[0] - 8)}" y="${F - 6}" width="34" height="6" rx="2" fill="${C.prop}"/>`);
    }
    if (pr === "padbench") {
      out.push(`<rect x="${f1(neck[0] - 12)}" y="${f1(hip[1] + 9)}" width="${f1(hip[0] - neck[0] + 42)}" height="6" rx="3" fill="${C.prop}"/>`, post(hip[0] - 10, hip[1] + 14, F), post(hip[0] + 24, hip[1] + 14, F));
    }
    if (pr === "roller") frontProps.push(`<circle cx="${f1(near.ank[0] + 3)}" cy="${f1(near.ank[1] + 1)}" r="4.6" fill="${C.propDark}"/>`);
    if (pr === "treadmill") {
      out.push(`<rect x="46" y="${F - 3}" width="104" height="8" rx="4" fill="${C.propDark}"/><rect x="50" y="${F - 1}" width="96" height="3" rx="1.5" fill="#475569"/>`);
      out.push(post(150, F - 3, 28, 6), ln([150, 28], [118, 40], 4, C.prop), `<rect x="136" y="22" width="22" height="10" rx="3" fill="${C.propDark}"/>`);
    }
    if (pr === "bike") {
      const hx = hip[0], gy = F;
      const rear = [hx - 36, gy - 22], front = [hx + 40, gy - 22];
      out.push(`<circle cx="${rear[0]}" cy="${rear[1]}" r="21" fill="none" stroke="${C.propDark}" stroke-width="3"/><circle cx="${front[0]}" cy="${front[1]}" r="21" fill="none" stroke="${C.propDark}" stroke-width="3"/>`);
      out.push(ln(rear, [hx + 2, hip[1] + 12], 3, C.prop), ln([hx + 2, hip[1] + 12], [hx + 28, gy - 48], 3, C.prop), ln([hx + 28, gy - 48], front, 3, C.prop), ln([hx + 28, gy - 48], [hx + 34, gy - 56], 3, C.prop), ln([hx - 8, hip[1] + 9], [hx + 8, hip[1] + 9], 5, C.propDark));
    }
  }
  // membres éloignés, cou, tronc, membres proches, tête
  out.push(drawLimbs(far, who, true));
  if (def.db) out.push(dumbbell(far, p.fa2));
  // tronc : taille nue (femme) ou t-shirt, épaule plus large
  const waist = lerp2(hip, neck, 0.5);
  if (W.topShort) out.push(cap(hip, waist, 8.4, 7.8, `url(#g-${who}-skin)`), cap(waist, neck, 8, 8.8, `url(#g-${who}-top)`), cap(hip, lerp2(hip, waist, 0.3), 9.2, 9, `url(#g-${who}-bottom)`));
  else out.push(cap(hip, neck, 8.6, 9.8, `url(#g-${who}-top)`), cap(hip, lerp2(hip, neck, 0.18), 9.2, 9, `url(#g-${who}-bottom)`));
  out.push(cap(neck, lerp2(neck, head, 0.7), 3.8, 3.6, `url(#g-${who}-skin)`));
  out.push(drawLimbs(near, who, false));
  if (def.db) out.push(dumbbell(near, p.fa));
  // barre avec disques
  if (def.plates === "hand") out.push(ln([near.hand[0], near.hand[1]], [near.hand[0], near.hand[1]], 1, "#000"), plate(near.hand, 11, false));
  if (def.plates === "neck") out.push(plate([neck[0] - 3, neck[1] + 1], 12, false));
  if (def.plates === "hip") out.push(plate([hip[0] + 2, hip[1] - 2], 11, def.big));
  // tête
  const rot = 180 - p.t;
  const hairBack = W.long
    ? `<circle cx="-11" cy="1.5" r="4.4" fill="${W.hair}"/><path d="M -12 3 Q -17 10 -12 16" fill="none" stroke="${W.hair}" stroke-width="4.2" stroke-linecap="round"/>`
    : "";
  out.push(
    `<g transform="translate(${f1(head[0])} ${f1(head[1])}) rotate(${f1(rot)})">` +
      hairBack +
      `<circle cx="-1" cy="0.5" r="9.4" fill="url(#g-${who}-skin)"/><circle cx="-9.4" cy="1.5" r="2" fill="${W.skin[1]}"/>` +
      `<path d="M -10.4 1.5 A 10.4 10.4 0 0 1 8.2 -6.4 Q 2 -4.6 -1 -1 Q -5 -0.4 -10.4 1.5 Z" fill="${W.hair}"/>` +
      `<path d="M -9.4 -2.6 Q 0 -6 9.2 -2.6" fill="none" stroke="${W.band}" stroke-width="2.8" stroke-linecap="round"/>` +
      `<ellipse cx="4.3" cy="0.9" rx="1.15" ry="1.5" fill="#1F2937"/><path d="M 2.6 -1.6 Q 4.5 -2.8 6.6 -1.6" fill="none" stroke="${W.hair}" stroke-width="0.9" stroke-linecap="round"/>` +
      `<path d="M 8.7 1.2 Q 10.4 3 8.7 3.8" fill="none" stroke="${W.skin[1]}" stroke-width="1" stroke-linecap="round"/><path d="M 3.2 5.2 Q 5.4 6.8 7.6 5" fill="none" stroke="#B45F4B" stroke-width="1.1" stroke-linecap="round"/>` +
    `</g>`
  );
  out.push(...frontProps);
  return out.join("");
}

export const CYCLE = (motion, exKey) => {
  const prep = prepare(motion, exKey);
  return prep.def.seg * prep.frames.length;
};
