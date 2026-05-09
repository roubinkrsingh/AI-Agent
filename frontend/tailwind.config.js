/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      boxShadow: {
        panel: "0 24px 80px rgba(15, 23, 42, 0.30)"
      },
      colors: {
        ink: "#08111f",
        mist: "#ecfeff",
        accent: "#0f766e",
        ember: "#fb923c"
      },
      backgroundImage: {
        "grid-fade":
          "radial-gradient(circle at top, rgba(34, 211, 238, 0.18), transparent 32%), radial-gradient(circle at bottom right, rgba(251, 146, 60, 0.14), transparent 30%)"
      }
    }
  },
  plugins: []
};

