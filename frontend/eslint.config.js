import globals from 'globals'
import tseslint from 'typescript-eslint'
import js from '@eslint/js'
export default [
  { ignores: ['dist', 'src/openapi.ts'] }, js.configs.recommended, ...tseslint.configs.recommended,
  { files: ['src/**/*.{ts,tsx}'], languageOptions: { globals: globals.browser } },
]
