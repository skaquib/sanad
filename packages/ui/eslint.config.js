import jsxA11y from "eslint-plugin-jsx-a11y";
import tseslint from "typescript-eslint";

export default tseslint.config(
  ...tseslint.configs.recommended,
  jsxA11y.flatConfigs.strict, // accessibility rules fail the build, not just warn
);
