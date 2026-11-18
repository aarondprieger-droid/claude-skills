# Code Generation Rules

Rules that apply to every BrightScript (`.brs`) and SceneGraph (`.xml`) file
written by `sdlc-03-roku-code-generator`.

There are two kinds of rule here:
- **Platform rules** (render thread, `invalid` guards, typed fields, observer
  cleanup, resolvable script URIs) apply in every repo. Follow them even if
  nearby code doesn't.
- **House style** (file layout, header comments, section dividers, naming,
  logger, include list) belongs to the repo. Follow the conventions in the
  approved `plan.md`: the model file and the repo profile. The layout shown
  below is a fallback for when neither says anything.

---

## Universal rules (all files)

- **No dead code.** No commented-out blocks, no unused variables, no functions
  that are defined but never called or observed.
- **No TODOs, FIXMEs or `AGENT NOTE:` comments** in committed code. If
  something is genuinely deferred, record it in `{EFFORT-DIR}/deviations.md`
  (what and why). That log reaches reviewers through the review report and
  the PR description; a comment in source would just be left for a teammate
  to delete.
- **No magic numbers or strings.** Named constants or inline string literals
  that appear more than once must be extracted. Single-use literals in `init()`
  are acceptable.
- **No silent failures.** Every code path that can fail (invalid data, missing
  node, network error) must handle the failure explicitly — at minimum a `return`
  guard with a comment.
- **Preserve existing behaviour.** EDIT operations must change only what the
  plan specifies. Do not refactor, rename, or reformat lines outside the
  planned change set.

---

## BrightScript (.brs) rules

### File structure

Order a `.brs` file the way its model file does. Copy the model's header
comment (or its absence) and section style rather than adding a new one.
Fallback order when there's no model:

```brightscript
' [ComponentName].brs — [one-sentence description of what this component does]

' --- Initialization ------------------------------------------

sub init()
  ' 1. Cache node references
  ' 2. Set initial state
  ' 3. Register observers
end sub

' --- Observers -----------------------------------------------

sub on[FieldName](event as object)
  value = event.getData()
  if value = invalid then return
  ' handler body
end sub

' --- Private helpers -----------------------------------------

function [helperName]([param] as [type]) as [type]
  ' implementation
end function
```

### Naming conventions

| Item | Convention | Example |
|------|-----------|---------|
| Sub/function names | camelCase | `onContentChange`, `fetchContent` |
| Local variables | camelCase | `contentItem`, `isValid` |
| `m.` references | camelCase | `m.titleLabel`, `m.fetchTask` |
| Constants | SCREAMING_SNAKE | `MAX_RETRIES = 3` |

### Sub vs function

- Use `sub` for procedures with no return value (event handlers, `init()`)
- Use `function` for anything that returns a value
- Always declare return types on `function`: `function getName() as string`
- Always declare parameter types: `sub onEvent(event as object)`

### m. scope discipline

- Cache all child node references in `init()` into `m.` variables:
  ```brightscript
  m.titleLabel = m.top.findNode("titleLabel")
  ```
- Never call `findNode()` inside a handler or helper — it walks the node tree
  on every call. Cache once in `init()`.
- Use `m.` only for state that must persist across calls. Local variables for
  everything else.
- Never write to `m.global` unless the plan explicitly requires it and the
  value is genuinely app-wide state.

### Observer registration

Always use `observeFieldScoped` (Roku OS 9.1+):
```brightscript
m.top.observeFieldScoped("content", "onContentChange")
```

Register all observers at the END of `init()`, after all node references and
initial state are set.

### Guards — always validate event data

```brightscript
sub onContentChange(event as object)
  content = event.getData()
  if content = invalid then return   ' guard — always first line

  ' safe to use content below
  m.titleLabel.text = content.title
end sub
```

For nested AA access on Roku OS 9.2+, use safe navigation:
```brightscript
title = content?.metadata?.title
```

For older targets, use explicit guards:
```brightscript
if content.metadata <> invalid then
  title = content.metadata.title
end if
```

### Task node creation

```brightscript
sub startFetch(contentId as string)
  m.fetchTask = CreateObject("roSGNode", "FetchContentTask")
  ' Observe BEFORE setting control
  m.fetchTask.observeFieldScoped("result", "onFetchResult")
  m.fetchTask.observeFieldScoped("error", "onFetchError")
  ' Set inputs
  m.fetchTask.contentId = contentId
  ' Start last
  m.fetchTask.control = "RUN"
end sub
```

Rule: observers BEFORE inputs BEFORE `control = "RUN"`.

---

## SceneGraph (.xml) rules

### File header comment

```xml
<?xml version="1.0" encoding="utf-8" ?>
<!--
  [ComponentName].[Screen|Cell|Dialog].xml
  [One-sentence description]
  Ticket: [TICKET-ID]
-->
<component name="[ComponentName]" extends="[BaseNode]">
```

### Interface field declarations

Every field must have:
- `id` — camelCase
- `type` — explicit, never omitted
- `onChange` — only when the component needs to react to external writes

```xml
<interface>
  <field id="content"     type="assocarray" onChange="onContentChange"/>
  <field id="isSelected"  type="boolean"    onChange="onSelectionChange"/>
  <field id="itemIndex"   type="integer"/>
</interface>
```

Do not add `onChange` to output-only fields (fields the component writes to,
not reads from).

### Script tag

```xml
<script type="text/brightscript" uri="pkg:/components/[role-folder]/[ComponentName].brs"/>
```

Always include `type="text/brightscript"`, and always use an absolute
`pkg:/` URI that matches the file's real path on disk. In both known repos
that means the component's own `.brs` beside its `.xml`, plus the shared
helpers the model file includes (`profile → layout.shared_code`, e.g.
`pkg:/components/shared/utils.brs` in cbs-roku,
`pkg:/components/utils/GenericUtils.brs` in video-roku). Include a shared
helper only if the component calls it.

### Children — static layout

Use `<children>` only for static, fixed layout elements that never change
structure at runtime. Dynamic children (lists, grids, conditionally shown nodes)
are created in code.

```xml
<children>
  <Poster id="thumbnail" width="320" height="180" translation="[0,0]"/>
  <Label  id="titleLabel" width="320" height="40" translation="[0,190]"
          font="font:MediumBoldSystemFont" color="0xFFFFFFFF"/>
</children>
```

### Colour values

Always use full 8-digit hex including alpha: `0xRRGGBBAA`
- Fully opaque white: `0xFFFFFFFF`
- Fully opaque black: `0x000000FF`
- 50% transparent black: `0x00000080`

### Translation

Use `translation="[x,y]"` for positioning. Values are in Roku's 1280×720
design coordinate space — the platform scales to the device's actual
resolution automatically.

### Extending the right base node

| Use case | Extends |
|----------|---------|
| Invisible container | `Group` |
| Container with background | `Rectangle` |
| Text only | `Label` |
| Image from URI | `Poster` |
| Full screen | `Group` (add background Rectangle as first child) |
| List/grid cell | `Group` |
| Async task | `Task` |
| Modal/dialog | `Group` (the Dialog node is for system dialogs — use Group for custom) |

---

## Commit hygiene rules

- Run a mental diff before every `git add` — only stage planned changes
- One logical unit per commit (see SKILL.md Step 4 for granularity rules)
- Never use `git add .` — always stage files explicitly by path
- Commit message body is optional but required when a deviation occurred
