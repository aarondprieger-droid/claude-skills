# Roku Channel Repo Conventions

Reference for the `sdlc-01-jira-ticket-ingestion` file-mapping step (Step 4).
Use this to locate files in a standard Roku-only dedicated repo.

---

## Standard directory layout

Components are **grouped by type** inside `components/`. Logic files are **flat** inside `source/`.

```
my-channel/
├── manifest                          # Required. Channel metadata
├── source/                           # BrightScript logic — flat, no subfolders
│   ├── main.brs                      # Entry point — RunUserInterface()
│   └── [ComponentName]Logic.brs     # One logic file per component
├── components/                       # SceneGraph components — grouped by type
│   ├── screens/                      # Full-screen components
│   │   └── [Name]Screen.xml
│   ├── cells/                        # List/grid row items
│   │   └── [Name]Cell.xml
│   └── dialogs/                      # Modals and overlays
│       └── [Name]Dialog.xml
├── images/                           # Static image assets (.png, .jpg)
├── fonts/                            # Custom fonts — optional
├── locale/                           # i18n strings — optional
│   └── en_US/
│       └── translations.xml
└── tests/ (or __tests__/)            # Test files — framework TBD
```

**Critical:** Always use the full path when mapping impacted files:
- `components/screens/HomeScreen.xml` — NOT `components/HomeScreen.xml`
- `components/cells/ContentCell.xml` — NOT `components/ContentCell.xml`
- `source/HomeScreenLogic.brs` — flat, no subfolder

---

## File naming conventions (common patterns)

| Pattern | Meaning |
|---------|---------|
| `[Name]Screen.xml` | A full-screen SceneGraph component |
| `[Name]Cell.xml` | A list/grid row item component |
| `[Name]Dialog.xml` | A modal or overlay component |
| `[Name]Logic.brs` | BrightScript logic paired with an `.xml` component |
| `[Name]Task.brs` | A BrightScript Task node (async work) |
| `[Name]Utils.brs` | Shared utility functions |
| `[Name]Api.brs` | API/network interaction layer |
| `Constants.brs` | App-wide constants |

> These are conventions, not enforced by Roku. Always scan the actual repo first
> and adapt to whatever naming the project already uses.

---

## Component ↔ logic file pairing

Every SceneGraph component has two paired files. The `.xml` lives in its type
subfolder; the `.brs` lives flat in `source/`:

```
components/cells/PlayerCard.xml     ← declares the component + interface fields
source/PlayerCardLogic.brs          ← init() function + observer handlers
```

The `.xml` file references the `.brs` via:
```xml
<script type="text/brightscript" uri="pkg:/source/PlayerCardLogic.brs"/>
```

When a ticket touches a component, BOTH files are almost always impacted.

**Determining the correct type subfolder:**

| Component type | Subfolder |
|---------------|-----------|
| Full-screen view | `components/screens/` |
| List or grid row item | `components/cells/` |
| Modal, overlay, popup | `components/dialogs/` |
| Task node (async work) | `components/` root (Tasks don't fit a UI type) |

---

## Task node pattern

Async operations (API calls, file I/O, heavy computation) use Task nodes:

```
components/[Name]Task.xml       ← Task component (extends="Task")
source/[Name]Task.brs           ← run() function body
```

If a ticket involves network fetching, background processing, or file reads,
look for an existing Task node first before assuming a new one must be created.

---

## Common second-order dependencies

When a ticket touches file X, also check these for potential impact:

| If X is... | Also check... |
|------------|--------------|
| A screen component | The parent scene or navigation stack that pushes it |
| A cell/row component | The grid or list component that instantiates it |
| A shared utility `.brs` | Every `.xml` that has a `<script>` tag pointing to it |
| `main.brs` | Almost everything — flag as high-risk change |
| `Constants.brs` | Any file that imports or reads the changed constants |
| A Task node | The component that creates and observes the task's fields |

---

## manifest fields to be aware of

If a ticket changes app identity, versioning, permissions, or deeplink behaviour,
`manifest` will need an edit. Common manifest fields:

```
title=My Channel
major_version=1
minor_version=2
build_version=00100
bs_const=DEBUG=false
requires_adb_keystore=false
```

---

## What to do if the repo deviates from this layout

1. Note the actual structure in the spec's open questions section.
2. Record the actual `components/` and `source/` paths found.
3. Proceed with file mapping using the actual paths.
4. Do NOT assume the standard layout if the scan reveals something different.
