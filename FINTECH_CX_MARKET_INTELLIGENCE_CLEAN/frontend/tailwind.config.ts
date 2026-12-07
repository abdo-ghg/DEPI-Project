import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cream: "#FCF8ED",
        sand: "#F6F2E7",
        beige: "#EFE8D4",
        biscuit: "#E7DEC5",
        line: "#E4DDC8",
        hair: "#EDE8DB",
        ink: "#2C2C2C",
        graphite: "#3C3C3B",
        ash: "#73726C",
        mist: "#8B8A83",
        purple: "#8966BD",
        plum: "#6B4C9A",
        lilac: "#EDE6F5",
        yellow: "#FFBC1A",
        butter: "#FFF3D2",
        flame: "#FF562B",
      },
      fontFamily: {
        sans: ["General Sans", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      fontSize: {
        display: ["50px", { lineHeight: "49px", letterSpacing: "-0.032em" }],
        hero: ["40px", { lineHeight: "41px", letterSpacing: "-0.03em" }],
        title: ["26px", { lineHeight: "30px", letterSpacing: "-0.02em" }],
        sub: ["20px", { lineHeight: "25px", letterSpacing: "-0.015em" }],
        body: ["15px", { lineHeight: "20px" }],
        small: ["13px", { lineHeight: "18px" }],
        micro: ["11px", { lineHeight: "14px", letterSpacing: "0.08em" }],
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
