/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#14171a",
        paper: "#faf9f6",
        accent: "#2f6f4f",
      },
    },
  },
  plugins: [],
};
