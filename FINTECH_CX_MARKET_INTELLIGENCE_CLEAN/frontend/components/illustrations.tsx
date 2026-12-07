export function IllustrationGrounded({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 200 220" className={className} fill="none" aria-hidden="true">
      {/* policy sheet, slightly off-axis */}
      <g transform="rotate(-7 104 96)">
        <rect x="72" y="34" width="72" height="94" fill="#FCF8ED" stroke="#2C2C2C" strokeWidth="2" />
        <path d="M126 34l18 18h-18z" fill="#FFBC1A" stroke="#2C2C2C" strokeWidth="2" />
        <path d="M84 60h28M84 72h42M84 84h36M84 96h24" stroke="#2C2C2C" strokeWidth="1.6" strokeLinecap="round" opacity="0.55" />
      </g>
      {/* speech bubble */}
      <path
        d="M34 96h78v52H70l-20 18v-18H34z"
        fill="#FCF8ED"
        stroke="#2C2C2C"
        strokeWidth="2.2"
        strokeLinejoin="round"
      />
      <path d="M48 112h50M48 126h34" stroke="#2C2C2C" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="94" cy="126" r="3" fill="#8966BD" />
      {/* verified mark */}
      <circle cx="128" cy="150" r="15" fill="#FFBC1A" stroke="#2C2C2C" strokeWidth="2" />
      <path d="M121 150l5 5 9-10" stroke="#2C2C2C" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IllustrationBank({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 200 220" className={className} fill="none" aria-hidden="true">
      <g transform="translate(8 10)">
        <path d="M42 76h96v74H42z" fill="#6B4C9A" />
        <path d="M30 52L90 20l60 32z" fill="#6B4C9A" />
      </g>
      <path d="M34 76h96v74H34z" fill="#FCF8ED" stroke="#2C2C2C" strokeWidth="2.2" />
      <path d="M22 52L82 20l60 32H22z" fill="#FCF8ED" stroke="#2C2C2C" strokeWidth="2.2" strokeLinejoin="round" />
      <path d="M22 52h120" stroke="#2C2C2C" strokeWidth="2.2" />
      <path d="M22 76h120" stroke="#2C2C2C" strokeWidth="2.2" />
      <path d="M46 84v58M66 84v58M82 84v58M98 84v58M114 84v58" stroke="#2C2C2C" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M16 150h132v10H16z" fill="#FCF8ED" stroke="#2C2C2C" strokeWidth="2.2" />
      <path d="M10 160h144v10H10z" fill="#FCF8ED" stroke="#2C2C2C" strokeWidth="2.2" />
      {/* rate coin */}
      <circle cx="140" cy="42" r="17" fill="#FFBC1A" stroke="#2C2C2C" strokeWidth="2.2" />
      <path d="M134 48l12-12" stroke="#2C2C2C" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="135.5" cy="37.5" r="2.4" fill="#2C2C2C" />
      <circle cx="144.5" cy="46.5" r="2.4" fill="#2C2C2C" />
    </svg>
  );
}

export function IllustrationGrounded2({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 200 220" className={className} fill="none" aria-hidden="true">
      <path
        d="M100 22l52 18v44c0 30-22 50-52 62-30-12-52-32-52-62V40z"
        fill="#FCF8ED"
        stroke="#2C2C2C"
        strokeWidth="2.4"
        strokeLinejoin="round"
      />
      <rect x="80" y="82" width="40" height="34" fill="#FFBC1A" stroke="#2C2C2C" strokeWidth="2.2" />
      <path d="M88 82V68a12 12 0 0124 0v14" stroke="#2C2C2C" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="100" cy="98" r="4" fill="#2C2C2C" />
      <path d="M100 98v9" stroke="#2C2C2C" strokeWidth="2.2" strokeLinecap="round" />
      <path d="M46 46l-8-8M154 46l8-8M100 10V2" stroke="#FCF8ED" strokeWidth="2" strokeLinecap="round" opacity="0.7" />
    </svg>
  );
}

export function TopArcs({ tone = "yellow" }: { tone?: "yellow" | "quiet" }) {
  const stroke = tone === "yellow" ? "#FFBC1A" : "#E4DDC8";
  return (
    <svg
      className="pointer-events-none absolute left-0 top-0 h-[150px] w-full"
      viewBox="0 0 1200 150"
      fill="none"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <path d="M-20 148C120 44 340 8 520 44s250 60 470-14" stroke={stroke} strokeWidth="1" />
      <path d="M620 150c70-70 160-96 240-70s180 24 300-24" stroke="#FF562B" strokeWidth="1" opacity="0.5" />
    </svg>
  );
}
