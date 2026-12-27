"use client";
import { useEffect, useRef, useState } from "react";
import { CYCLE, figureSvg } from "./figure-engine";

/** Personnage animé qui fait l'exercice (dessiné en SVG, aucune image externe). */
export function Figure({ motion = "squat", className = "", animate = true, label }) {
  const ref = useRef(null);
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    setReduced(window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false);
  }, []);
  useEffect(() => {
    const g = ref.current;
    if (!g) return undefined;
    const draw = (t) => { g.innerHTML = figureSvg(motion, t); };
    if (!animate || reduced) { draw(0.3); return undefined; }
    let raf; const start = performance.now();
    const loop = (now) => { draw(((now - start) / 1000) % CYCLE(motion)); raf = requestAnimationFrame(loop); };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [motion, animate, reduced]);
  return (
    <svg viewBox="0 -16 200 166" className={className} role="img" aria-label={label || "Démonstration de l'exercice"}>
      <g ref={ref} />
    </svg>
  );
}

/** Visage du coach (illustration originale). */
export function CoachAvatar({ mood = "calm", who = "salma", size = 56 }) {
  const salma = who === "salma";
  const skin = salma ? "#F1C09B" : "#D9A27E";
  const hair = "#2A2437";
  const mouth = mood === "alert" ? "M 22 40 Q 28 38 34 40" : mood === "calm" ? "M 22 39 Q 28 43 34 39" : "M 20 38 Q 28 48 36 38 Z";
  return (
    <svg width={size} height={size} viewBox="0 0 56 56" role="img" aria-label={`Coach ${salma ? "Salma" : "Karim"}`} className="shrink-0 rounded-full bg-brand-50">
      <circle cx="28" cy="28" r="28" fill={salma ? "#DDF5EC" : "#E3EAFB"} />
      {salma && <circle cx="45" cy="16" r="6" fill={hair} />}
      <path d="M 12 54 Q 14 42 28 42 Q 42 42 44 54 Z" fill="#10A07A" />
      <circle cx="28" cy="27" r="13" fill={skin} />
      <path d={salma ? "M 14.5 27 Q 14 11 28 12 Q 42 11 41.5 27 Q 38 18 28 18 Q 18 18 14.5 27 Z" : "M 14.5 25 Q 15 12 28 12 Q 41 12 41.5 25 Q 36 17 28 17 Q 20 17 14.5 25 Z"} fill={hair} />
      <path d="M 14.5 22 Q 28 15 41.5 22" fill="none" stroke="#FF7A59" strokeWidth="3" strokeLinecap="round" />
      <circle cx="23" cy="28" r="1.6" fill="#1F2937" /><circle cx="33" cy="28" r="1.6" fill="#1F2937" />
      <path d={mouth} fill={mood === "alert" || mood === "calm" ? "none" : "#fff"} stroke="#B45F4B" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}
