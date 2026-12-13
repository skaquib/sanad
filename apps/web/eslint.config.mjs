import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

// core-web-vitals includes eslint-plugin-jsx-a11y and React hooks rules.
const config = [
  ...nextVitals,
  ...nextTs,
  { ignores: [".next/**", "node_modules/**", "src/lib/api/schema.d.ts", "playwright-report/**"] },
];

export default config;
