import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
    "./providers/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#132238",
        slate: "#4e647a",
        mist: "#eef4f7",
        sand: "#f5efe3",
        ember: "#de6f49",
        moss: "#2f7a68",
        amber: "#d9a63a",
        paper: "#f9fbfc"
      },
      boxShadow: {
        panel: "0 18px 48px rgba(19, 34, 56, 0.12)",
        soft: "0 10px 30px rgba(47, 122, 104, 0.08)"
      },
      borderRadius: {
        xl2: "1.5rem"
      },
      backgroundImage: {
        "shell-gradient":
          "radial-gradient(circle at top left, rgba(222,111,73,0.18), transparent 34%), radial-gradient(circle at bottom right, rgba(47,122,104,0.18), transparent 30%), linear-gradient(145deg, #f9fbfc, #eef4f7)"
      }
    }
  },
  plugins: []
};

export default config;
