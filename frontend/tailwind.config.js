/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        forest: "#182B24",
        sage: "#7EA88D",
        ivory: "#F6F5F0",
        charcoal: "#26332C",
      },
    },
  },
  plugins: [],
};
