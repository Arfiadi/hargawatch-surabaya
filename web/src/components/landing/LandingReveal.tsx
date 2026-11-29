"use client";

import { useEffect } from "react";

/**
 * LandingReveal — scroll-reveal + hero entry.
 *
 * Two behaviours, both degrade gracefully:
 * 1. Hero entry   — h1, lead, CTA stagger in on mount (translateY + fade).
 * 2. Scroll reveal — [data-reveal] blocks enter and exit as they cross the viewport.
 *
 * All motion respects prefers-reduced-motion via the .js class gate.
 */
export default function LandingReveal() {
  useEffect(() => {
    document.documentElement.classList.add("js");

    const reduce =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    /* ── 1. Hero entry stagger ─────────────────────────────────────── */
    if (!reduce) {
      const heroTargets = document.querySelectorAll<HTMLElement>("[data-hero-enter]");
      heroTargets.forEach((el, i) => {
        el.style.setProperty("--hero-i", String(i));
      });
    }

    /* ── 2. Scroll-reveal (IntersectionObserver) ───────────────────── */
    const revealIo = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          entry.target.classList.toggle("is-in", entry.isIntersecting);
        }
      },
      { rootMargin: "0px 0px -10% 0px" }
    );
    document.querySelectorAll("[data-reveal]").forEach((el) => revealIo.observe(el));

    return () => {
      revealIo.disconnect();
      document.documentElement.classList.remove("js");
    };
  }, []);

  return null;
}
