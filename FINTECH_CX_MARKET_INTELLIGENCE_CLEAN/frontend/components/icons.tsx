import type { ReactNode, SVGProps } from "react";

type Props = SVGProps<SVGSVGElement> & { size?: number };

function Svg({ size = 20, children, ...rest }: Props & { children: ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.4}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      {...rest}
    >
      {children}
    </svg>
  );
}

export function IconOverview(p: Props) {
  return (
    <Svg {...p} fill="currentColor" stroke="none">
      <path d="M4 4.2h6.6v7.2H4z" />
      <path d="M13.4 4.2H20v4.4h-6.6z" />
      <path d="M13.4 11.2H20v8.6h-6.6z" />
      <path d="M4 14h6.6v5.8H4z" />
    </Svg>
  );
}

export function IconInbox(p: Props) {
  return (
    <Svg {...p}>
      <path d="M4.2 5.4h15.6v10.2h-7.6L8 19.2v-3.6H4.2z" />
    </Svg>
  );
}

export function IconMarket(p: Props) {
  return (
    <Svg {...p}>
      <path d="M4 3.8v16.4h16" />
      <path d="M7.6 16.6v-3.4" />
      <path d="M12 16.6V8.4" />
      <path d="M16.4 16.6v-6" />
    </Svg>
  );
}

export function IconTenants(p: Props) {
  return (
    <Svg {...p}>
      <path d="M12 3.4l8 4.2-8 4.2-8-4.2z" />
      <path d="M4 12.2l8 4.2 8-4.2" />
      <path d="M4 16.2l8 4.2 8-4.2" />
    </Svg>
  );
}

export function IconWidget(p: Props) {
  return (
    <Svg {...p}>
      <path d="M3.8 4.6h13.4v9.2H3.8z" />
      <path d="M7 19.4l3.2-3.4" />
      <path d="M19.6 9.6h.6v9.4h-9.4v-2.2" />
    </Svg>
  );
}

export function IconSearch(p: Props) {
  return (
    <Svg {...p}>
      <circle cx="10.7" cy="10.7" r="6.1" />
      <path d="M15.2 15.2L20 20" />
    </Svg>
  );
}

export function IconArrowUpRight(p: Props) {
  return (
    <Svg {...p}>
      <path d="M7 17L17 7" />
      <path d="M9.2 7H17v7.8" />
    </Svg>
  );
}

export function IconBolt(p: Props) {
  return (
    <Svg {...p} fill="currentColor" stroke="none">
      <path d="M13.6 2.8L6 13.7h4.6L9.8 21.2l7.6-10.9h-4.6z" />
    </Svg>
  );
}

export function IconDoc(p: Props) {
  return (
    <Svg {...p}>
      <path d="M6.2 3.4h7.2L18 7.9v12.7H6.2z" />
      <path d="M13.4 3.4V8H18" />
      <path d="M9 12h6M9 15.4h6" />
    </Svg>
  );
}

export function IconCheck(p: Props) {
  return (
    <Svg {...p} strokeWidth={2}>
      <path d="M5.6 12.6l4 4 8.8-9" />
    </Svg>
  );
}

export function IconCopy(p: Props) {
  return (
    <Svg {...p}>
      <path d="M8.6 8.4h10v11.2h-10z" />
      <path d="M5.4 15.6V4.4h10" />
    </Svg>
  );
}

export function IconUpload(p: Props) {
  return (
    <Svg {...p}>
      <path d="M12 16.2V4.6" />
      <path d="M7.4 9.2L12 4.6l4.6 4.6" />
      <path d="M4.6 19.4h14.8" />
    </Svg>
  );
}

export function IconPercent(p: Props) {
  return (
    <Svg {...p}>
      <path d="M6.4 17.6L17.6 6.4" />
      <circle cx="7.4" cy="7.4" r="2.1" />
      <circle cx="16.6" cy="16.6" r="2.1" />
    </Svg>
  );
}

export function IconFlag(p: Props) {
  return (
    <Svg {...p}>
      <path d="M6 21V3.8" />
      <path d="M6 4.6h11.4l-2.2 3.8 2.2 3.8H6" />
    </Svg>
  );
}

export function IconRoute(p: Props) {
  return (
    <Svg {...p}>
      <circle cx="6.2" cy="5.6" r="2.2" />
      <circle cx="17.8" cy="18.4" r="2.2" />
      <path d="M6.2 7.8v3.4a4 4 0 004 4h3.6a4 4 0 014 4v-1" />
    </Svg>
  );
}

export function IconClock(p: Props) {
  return (
    <Svg {...p}>
      <circle cx="12" cy="12" r="7.6" />
      <path d="M12 7.6V12l3 1.8" />
    </Svg>
  );
}

export function IconLock(p: Props) {
  return (
    <Svg {...p}>
      <path d="M5.6 10.6h12.8v9.8H5.6z" />
      <path d="M8.4 10.6V7.8a3.6 3.6 0 017.2 0v2.8" />
    </Svg>
  );
}

export function IconShield(p: Props) {
  return (
    <Svg {...p}>
      <path d="M12 3.2l7.2 2.6v6.4c0 4-3 6.9-7.2 8.6-4.2-1.7-7.2-4.6-7.2-8.6V5.8z" />
    </Svg>
  );
}

export function IconPlus(p: Props) {
  return (
    <Svg {...p}>
      <path d="M12 5v14M5 12h14" />
    </Svg>
  );
}

export function IconCaret(p: Props) {
  return (
    <Svg {...p}>
      <path d="M6.6 9.4L12 14.6l5.4-5.2" />
    </Svg>
  );
}

export function IconClose(p: Props) {
  return (
    <Svg {...p}>
      <path d="M6.4 6.4l11.2 11.2M17.6 6.4L6.4 17.6" />
    </Svg>
  );
}

export function IconFilter(p: Props) {
  return (
    <Svg {...p}>
      <path d="M4 7h16M7 12h10M10 17h4" />
    </Svg>
  );
}

export function IconSend(p: Props) {
  return (
    <Svg {...p}>
      <path d="M4.4 12L19.6 4.8l-3.4 15.4-4.6-6.2z" />
      <path d="M11.6 14l4.4-6" />
    </Svg>
  );
}

export function IconGlobe(p: Props) {
  return (
    <Svg {...p}>
      <circle cx="12" cy="12" r="7.8" />
      <path d="M4.2 12h15.6" />
      <path d="M12 4.2c2.4 2.2 3.6 4.8 3.6 7.8s-1.2 5.6-3.6 7.8c-2.4-2.2-3.6-4.8-3.6-7.8s1.2-5.6 3.6-7.8z" />
    </Svg>
  );
}

export function IconUsers(p: Props) {
  return (
    <Svg {...p}>
      <circle cx="9.4" cy="8.6" r="3.2" />
      <path d="M3.8 19.4c0-3 2.5-5.2 5.6-5.2s5.6 2.2 5.6 5.2" />
      <path d="M16.2 6.2a3 3 0 010 5.6" />
      <path d="M17.4 14.6c2 .6 3.4 2.4 3.4 4.8" />
    </Svg>
  );
}

export function IconEye(p: Props) {
  return (
    <Svg {...p}>
      <path d="M2.8 12S6 6.4 12 6.4 21.2 12 21.2 12 18 17.6 12 17.6 2.8 12 2.8 12z" />
      <circle cx="12" cy="12" r="2.6" />
    </Svg>
  );
}

export function IconCode(p: Props) {
  return (
    <Svg {...p}>
      <path d="M8.8 6.8L3.8 12l5 5.2" />
      <path d="M15.2 6.8l5 5.2-5 5.2" />
    </Svg>
  );
}

export function IconSpark(p: Props) {
  return (
    <Svg {...p}>
      <path d="M12 3.6l1.8 5 5 1.8-5 1.8-1.8 5-1.8-5-5-1.8 5-1.8z" />
    </Svg>
  );
}

export function IconStar(p: Props) {
  return (
    <Svg {...p}>
      <path d="M12 3.6l2.6 5.4 5.9.8-4.3 4.1 1.1 5.9-5.3-2.9-5.3 2.9 1.1-5.9L3.5 9.8l5.9-.8z" />
    </Svg>
  );
}

export function IconWallet(p: Props) {
  return (
    <Svg {...p}>
      <path d="M3.8 7.4h16.4v11.2H3.8z" />
      <path d="M3.8 7.4V5.2h12.4v2.2" />
      <path d="M15.2 12.6h5v3.2h-5a1.6 1.6 0 010-3.2z" />
    </Svg>
  );
}

export function IconList(p: Props) {
  return (
    <Svg {...p}>
      <path d="M8.6 6.4h11M8.6 12h11M8.6 17.6h11" />
      <path d="M4.6 6.4h.01M4.6 12h.01M4.6 17.6h.01" strokeWidth={2.2} />
    </Svg>
  );
}

export function IconLogout(p: Props) {
  return (
    <Svg {...p}>
      <path d="M14.4 4.6H5.6v14.8h8.8" />
      <path d="M11.4 12h9M17.2 8.4l3.6 3.6-3.6 3.6" />
    </Svg>
  );
}

export function IconServer(p: Props) {
  return (
    <Svg {...p}>
      <path d="M4 5.4h16v5.2H4zM4 13.4h16v5.2H4z" />
      <path d="M7.2 8h.01M7.2 16h.01" strokeWidth={2.2} />
    </Svg>
  );
}

export function IconTicket(p: Props) {
  return (
    <Svg {...p}>
      <path d="M3.8 8.4h16.4v3a2 2 0 000 4v3H3.8v-3a2 2 0 000-4z" />
      <path d="M12 9.6v1.8M12 14.6v1.8" />
    </Svg>
  );
}
