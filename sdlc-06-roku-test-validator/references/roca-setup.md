# roca Setup Reference

Reference for `sdlc-06-roku-test-validator` Step 1 — confirming roca is installed
and configured correctly before writing any tests.

---

## What roca is

roca (@rokucommunity/roca) is a headless BrightScript unit test runner built
on top of Jest. It interprets BrightScript files using the `brs` interpreter,
so tests run without a Roku device or emulator. It is fast, deterministic,
and CI-friendly.

**What roca CAN test:**
- Pure BrightScript logic (data transformation, validation, state management)
- Observer handler functions (by calling them directly with mock event data)
- Task node `run()` functions (with mocked `roUrlTransfer` and `roFileSystem`)
- Utility functions and helpers

**What roca CANNOT test:**
- SceneGraph rendering or visual layout
- Focus chain behaviour
- Key press / remote input handling
- Actual network requests (must be mocked)
- Device-specific platform behaviour (fonts, overscan, resolution scaling)

---

## Expected project files

### package.json (minimum required entries)

```json
{
  "scripts": {
    "test": "roca",
    "lint": "bslint"
  },
  "devDependencies": {
    "@rokucommunity/roca": "^0.4.0",
    "@rokucommunity/bslint": "^0.8.0"
  }
}
```

If `@rokucommunity/roca` is absent from `devDependencies`, roca is not
installed. Present the install command to the human — do not run npm installs
autonomously.

### bsconfig.json (minimum required entries)

```json
{
  "rootDir": "./",
  "files": [
    "source/**/*.brs",
    "components/**/*.xml",
    "manifest"
  ],
  "plugins": [
    "@rokucommunity/roca"
  ]
}
```

Key things to verify:
- `"plugins"` array contains `"@rokucommunity/roca"` — required for roca to
  discover test files
- `"rootDir"` points to the channel root (where `manifest` lives)
- `"files"` globs cover both `source/` and `components/`

If `bsconfig.json` does not exist, it may need to be created. Present the
minimum config above to the human and ask them to confirm before creating it.

### .bslintrc (optional but recommended)

If bslint is configured, look for `.bslintrc` or `bslintrc.json`:

```json
{
  "rules": {
    "no-stop": "error",
    "consistent-return": "warn",
    "no-print": "warn"
  }
}
```

If this file doesn't exist, bslint will use defaults. Note "lint not
configured with custom rules" in the validation report but do not block.

---

## Installation instructions (present to human if roca is missing)

```bash
# From the channel repo root
npm install --save-dev @rokucommunity/roca @rokucommunity/bslint

# Verify install
npx roca --version
npx bslint --version
```

After install, the human must also add the roca plugin to `bsconfig.json`
(see above). Confirm both steps are done before proceeding to Step 2.

---

## Running roca

```bash
# Run all tests
npx roca

# Run tests for a specific file
npx roca --testFiles source/__tests__/PlayerCardLogic.test.brs

# Run with verbose output (recommended for CI debugging)
npx roca --verbose
```

---

## GitHub Actions integration

The CI workflow should run tests on every PR to `develop`. Expected workflow
file location: `.github/workflows/ci.yml`

Minimum required steps:

```yaml
name: CI

on:
  pull_request:
    branches: [develop]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '18'
          cache: 'npm'
      - run: npm ci
      - run: npm run lint        # bslint — warnings ok, errors fail build
      - run: npm test            # roca — any failure fails build
```

If this workflow file doesn't exist yet, note it in the validation report
as a recommended setup item. Do not create it autonomously — present it to
the human as a suggestion.

---

## Troubleshooting common roca issues

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `roca: command not found` | Not installed or not in PATH | `npm install --save-dev @rokucommunity/roca` |
| `Cannot find module '@rokucommunity/roca'` | Plugin missing from bsconfig.json | Add to `"plugins"` array |
| Tests discovered but all skipped | Test function name doesn't match `test_*` pattern | Rename handler functions to start with `test_` |
| `brs` interpreter error on platform objects | Using `roUrlTransfer`, `roSGNode` etc. directly in tests | Mock them — see roca-patterns.md |
| 0 tests found | `__tests__/` directory not in bsconfig `files` glob | Ensure `source/**/*.brs` covers `source/__tests__/` |
