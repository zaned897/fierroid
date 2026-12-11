/** Iconos decorativos de trazo uniforme para los pasos y los sellos del home. */
export default function HomeIcon({ tipo }) {
  return (
    <svg viewBox="0 0 48 48" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      {tipo === "arete" && <><path d="M18 14V9a6 6 0 0 1 12 0v5l10 12v16H8V26Z" /><circle cx="24" cy="10" r="1.5" /></>}
      {tipo === "bascula" && <><path d="M12 6h24a4 4 0 0 1 4 4l4 30a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3l4-30a4 4 0 0 1 4-4Z" /><circle cx="24" cy="23" r="10" /><path d="m24 23 5-6M24 13v3" /></>}
      {tipo === "sin-senal" && <><path d="M9 40v-5M18 40v-11M27 40V22M36 40V14M6 7l36 36" /></>}
      {tipo === "guardado" && <><ellipse cx="24" cy="10" rx="14" ry="5" /><path d="M10 10v27c0 2.8 6.3 5 14 5s14-2.2 14-5V10" /><path d="m17 26 5 5 9-10" /></>}
      {tipo === "bandera" && <><path d="M12 44V5M12 7h24l-5 8.5 5 8.5H12" /></>}
      {tipo === "nube" && <><path d="M12 35a10 10 0 0 1-1-20 13 13 0 0 1 25-1 10 10 0 0 1 1 21M24 43V24m-8 8 8-8 8 8" /></>}
    </svg>
  );
}
