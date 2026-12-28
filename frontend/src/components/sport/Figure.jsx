"use client";
import { useEffect, useRef, useState } from "react";
import { CYCLE, figureDefs, figureSvg } from "./figure-engine";

/* Images / vidéos personnalisées (ex. générées par IA) : on les met dans public/sport/media et on les déclare
   dans public/sport/media/manifest.json. Sans fichier, on garde le personnage animé dessiné en SVG. */
let manifestPromise = null;
function loadManifest() {
  if (!manifestPromise) {
    manifestPromise = fetch("/sport/media/manifest.json").then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
  }
  return manifestPromise;
}
export function useMedia() {
  const [m, setM] = useState({});
  useEffect(() => { let alive = true; loadManifest().then((x) => alive && setM(x || {})); return () => { alive = false; }; }, []);
  return m;
}

/** Personnage animé qui fait l'exercice (dessiné en SVG, aucune image externe). */
export function Figure({ motion = "squat", exKey, who = "salma", className = "", animate = true, label }) {
  const ref = useRef(null);
  const [reduced, setReduced] = useState(false);
  useEffect(() => { setReduced(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false); }, []);
  useEffect(() => {
    const g = ref.current;
    if (!g) return undefined;
    const draw = (t) => { g.innerHTML = figureSvg(motion, t, { who, exKey }); };
    if (!animate || reduced) { draw(0.3); return undefined; }
    let raf; const start = performance.now();
    const cycle = CYCLE(motion, exKey);
    const loop = (now) => { draw((Math.max(0, now - start) / 1000) % cycle); raf = requestAnimationFrame(loop); };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [motion, exKey, who, animate, reduced]);
  return (
    <svg viewBox="0 -16 200 166" className={className} role="img" aria-label={label || "Démonstration de l'exercice"}>
      <defs dangerouslySetInnerHTML={{ __html: figureDefs(who) }} />
      <g ref={ref} />
    </svg>
  );
}

/** Média d'un exercice : vidéo/image fournie si elle existe, sinon le personnage SVG. */
export function ExerciseMedia({ motion, exKey, who, className = "", label, variant }) {
  const media = useMedia();
  const key = [exKey, variant, motion].find((k) => k && (media.videos?.[k] || media.images?.[k]));
  if (key && media.videos?.[key]) {
    return <video src={`/sport/media/${media.videos[key]}`} className={`${className} object-contain`} autoPlay loop muted playsInline aria-label={label} />;
  }
  if (key && media.images?.[key]) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={`/sport/media/${media.images[key]}`} alt={label || ""} className={`${className} object-contain`} />;
  }
  return <Figure motion={motion} exKey={variant || exKey} who={who} className={className} label={label} />;
}

/** Visage du coach (illustration originale, ou image fournie dans le manifest). */
export function CoachAvatar({ mood = "calm", who = "salma", size = 56 }) {
  const media = useMedia();
  const custom = media.coach?.[who];
  if (custom) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={`/sport/media/${custom}`} alt={`Coach ${who}`} width={size} height={size} className="shrink-0 rounded-full object-cover" />;
  }
  const salma = who === "salma";
  const skin = salma ? "#F1C09B" : "#D9A27E";
  const hair = salma ? "#2B1B17" : "#1C1917";
  const mouth = mood === "alert" ? "M 22 40 Q 28 38 34 40" : mood === "calm" ? "M 22 39 Q 28 43 34 39" : "M 20 38 Q 28 48 36 38 Z";
  return (
    <svg width={size} height={size} viewBox="0 0 56 56" role="img" aria-label={`Coach ${salma ? "Salma" : "Karim"}`} className="shrink-0 rounded-full">
      <defs>
        <linearGradient id={`bg-${who}`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={salma ? "#FFE4EA" : "#DBEAFE"} /><stop offset="1" stopColor={salma ? "#FDA4B4" : "#93C5FD"} /></linearGradient>
        <linearGradient id={`sk-${who}`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={skin} /><stop offset="1" stopColor={salma ? "#DDA47E" : "#C48860"} /></linearGradient>
      </defs>
      <circle cx="28" cy="28" r="28" fill={`url(#bg-${who})`} />
      {salma && <><circle cx="14" cy="22" r="6" fill={hair} /><path d="M 12 24 Q 6 36 13 46" fill="none" stroke={hair} strokeWidth="6" strokeLinecap="round" /></>}
      <path d="M 10 56 Q 12 42 28 42 Q 44 42 46 56 Z" fill={salma ? "#E11D48" : "#1D4ED8"} />
      <rect x="24" y="36" width="8" height="8" rx="3" fill={`url(#sk-${who})`} />
      <circle cx="29" cy="27" r="13" fill={`url(#sk-${who})`} />
      <path d={salma ? "M 15 27 Q 14 11 29 12 Q 44 12 43 26 Q 38 17 28 18 Q 20 19 15 27 Z" : "M 15 25 Q 16 11 29 12 Q 43 12 43 25 Q 37 17 28 17 Q 21 17 15 25 Z"} fill={hair} />
      <path d="M 15.5 22 Q 29 15 43 22" fill="none" stroke="#FACC15" strokeWidth="3" strokeLinecap="round" />
      <ellipse cx="34.5" cy="28" rx="1.6" ry="2" fill="#1F2937" /><ellipse cx="25" cy="28" rx="1.6" ry="2" fill="#1F2937" />
      <path d="M 22.5 24.5 Q 25 23 27.5 24.5 M 32 24.5 Q 34.5 23 37 24.5" fill="none" stroke={hair} strokeWidth="1" strokeLinecap="round" />
      <path d={mouth} transform="translate(1 0)" fill={mood === "alert" || mood === "calm" ? "none" : "#fff"} stroke="#B45F4B" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}
