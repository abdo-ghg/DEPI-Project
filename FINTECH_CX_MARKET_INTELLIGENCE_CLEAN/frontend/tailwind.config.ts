import type { Config } from "tailwindcss";

const withOpacity = (varName: string) => `rgb(var(${varName}) / <alpha-value>)`;

const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cream: withOpacity("--c-cream"),
        sand: withOpacity("--c-sand"),
        beige: withOpacity("--c-beige"),
        biscuit: withOpacity("--c-biscuit"),
        line: withOpacity("--c-line"),
        hair: withOpacity("--c-hair"),
        ink: withOpacity("--c-ink"),
        graphite: withOpacity("--c-graphite"),
        ash: withOpacity("--c-ash"),
        mist: withOpacity("--c-mist"),
        purple: withOpacity("--c-purple"),
        plum: withOpacity("--c-plum"),
        lilac: withOpacity("--c-lilac"),
        yellow: withOpacity("--c-yellow"),
        butter: withOpacity("--c-butter"),
        flame: withOpacity("--c-flame"),
      },
      fontFamily: {
        sans: ["General Sans", "Segoe UI", "Tahoma", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      fontSize: {
        display: ["48px", { lineHeight: "52px", letterSpacing: "-0.02em" }],
        hero: ["38px", { lineHeight: "42px", letterSpacing: "-0.02em" }],
        title: ["26px", { lineHeight: "32px", letterSpacing: "-0.01em" }],
        sub: ["20px", { lineHeight: "26px" }],
        body: ["15px", { lineHeight: "22px" }],
        small: ["13px", { lineHeight: "18px" }],
        micro: ["11px", { lineHeight: "14px", letterSpacing: "0.06em" }],
      },
      borderRadius: {
        none: "0px",
        xs: "2px",
        sm: "4px",
        md: "8px",
        lg: "12px",
      },
    },
  },
  plugins: [],
};

export default config;
