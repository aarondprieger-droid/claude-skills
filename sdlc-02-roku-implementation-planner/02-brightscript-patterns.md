# BrightScript + SceneGraph Design Patterns

Reference for the `sdlc-02-roku-implementation-planner` during Step 2 (convention scan)
and Step 3 (file plan design).

**How to use this file.** The platform behaviour here (Task threads,
observers, field types, `invalid` handling) holds in every Roku repo.
**Paths, file names, base classes and include lists are illustrative only.**
In a real plan they come from the repo profile (`layout.roles`,
`conv.file_naming`, `conv.task_base`, `layout.shared_code`) and from the
model file chosen in Step 1. For example, a cbs-roku task extends `BaseTask`
and lives in `components/tasks/<domain>/`; a video-roku one extends
`BaseService` in `components/services/`. Neither extends raw `Task`, as the
minimal examples below do.

---

## Component–logic pairing (the fundamental unit)

Every SceneGraph component consists of two files, normally side by side in
the same `components/` folder (that's the rule in both known repos; check
`profile → layout.logic_placement`):

```
components/<role-folder>/PlayerCard.xml   ← declares structure and interface
components/<role-folder>/PlayerCard.brs   ← implements behaviour
```

The `.xml` file links to the `.brs` via:
```xml
<component name="PlayerCard" extends="Group">
  <interface>
    <field id="content" type="assocarray" onChange="onContentChange"/>
  </interface>
  <script type="text/brightscript" uri="pkg:/components/<role-folder>/PlayerCard.brs"/>
  <!-- plus the shared helpers the model file includes, e.g. pkg:/components/shared/utils.brs -->
  <children>
    <!-- static layout here -->
  </children>
</component>
```

---

## init() function structure

Standard order inside every `init()`:

```brightscript
sub init()
  ' 1. Get references to child nodes defined in XML
  m.thumbnail  = m.top.findNode("thumbnail")
  m.titleLabel = m.top.findNode("titleLabel")

  ' 2. Set initial visual state
  m.thumbnail.width  = 320
  m.thumbnail.height = 180

  ' 3. Register observers (use Scoped where available)
  m.top.observeFieldScoped("content", "onContentChange")
  m.top.observeFieldScoped("focusState", "onFocusChange")
end sub
```

**Rules:**
- Always use `m.top.findNode()` — never traverse with `m.top.getChild()`
- Set references before using them
- Observers last, after all state is initialised

---

## observeField vs observeFieldScoped

Always prefer `observeFieldScoped` when available (Roku OS 9.1+):

```brightscript
' PREFERRED — automatically unregisters when component is destroyed
m.top.observeFieldScoped("content", "onContentChange")

' AVOID — persists after component is destroyed, can cause memory leaks
m.top.observeField("content", "onContentChange")
```

Use `observeField` only when targeting Roku OS < 9.1.

---

## Observer handler signature

Handlers receive an `roSGNodeEvent` object:

```brightscript
sub onContentChange(event as object)
  content = event.getData()   ' returns the new field value
  if content = invalid then return
  m.titleLabel.text = content.title
  m.thumbnail.uri   = content.thumbnailUrl
end sub
```

**Guard pattern** — always validate before using:
```brightscript
sub onContentChange(event as object)
  content = event.getData()
  if content = invalid or content = {} then return  ' guard

  ' safe to use content here
end sub
```

---

## Task node pattern (async operations)

Use Task nodes for all network calls, file I/O, or CPU-heavy work. Never block
the render thread.

### Task XML (`components/<task-folder>/FetchContentTask.xml`):
```xml
<component name="FetchContentTask" extends="Task">
  <interface>
    <field id="contentId"  type="string"/>       <!-- input -->
    <field id="result"     type="assocarray"/>   <!-- output -->
    <field id="error"      type="string"/>       <!-- output -->
  </interface>
  <script type="text/brightscript" uri="pkg:/components/<task-folder>/FetchContentTask.brs"/>
</component>
```

### Task BrightScript (`components/<task-folder>/FetchContentTask.brs`):
```brightscript
sub runCpuThread()   ' Note: called "run" in older Roku OS versions
  contentId = m.top.contentId
  if contentId = "" or contentId = invalid then
    m.top.error = "missing contentId"
    return
  end if

  request  = CreateObject("roUrlTransfer")
  request.SetUrl("https://api.example.com/content/" + contentId)
  response = request.GetToString()

  parsed = ParseJson(response)
  if parsed = invalid then
    m.top.error = "parse error"
  else
    m.top.result = parsed
  end if
end sub
```

### Calling component creates and observes the task:
```brightscript
sub fetchContent(contentId as string)
  m.fetchTask = CreateObject("roSGNode", "FetchContentTask")
  m.fetchTask.observeFieldScoped("result", "onFetchResult")
  m.fetchTask.observeFieldScoped("error",  "onFetchError")
  m.fetchTask.contentId = contentId
  m.fetchTask.control   = "RUN"
end sub

sub onFetchResult(event as object)
  result = event.getData()
  if result = invalid then return
  m.top.content = result  ' pass to own interface field
end sub

sub onFetchError(event as object)
  error = event.getData()
  ' handle error state
end sub
```

**Rules:**
- Always set observers BEFORE setting `control = "RUN"`
- Input fields set before `control = "RUN"` are safe to read in `run()`
- Use separate `result` and `error` fields — never reuse the same field for both
- Do NOT use `roUrlTransfer` outside of a Task node

---

## Content node vs assocarray for data

For simple data payloads passed between components, use `assocarray` fields:
```xml
<field id="content" type="assocarray"/>
```

Use `roSGNode` / `ContentNode` only when data will drive a `RowList`, `Grid`,
or other node that expects `ContentNode` trees. Don't over-engineer.

---

## Safe navigation for deep AA access

BrightScript will crash on invalid AA access. Use guarded access:

```brightscript
' UNSAFE — crashes if content is invalid
title = content.metadata.title

' SAFE
if content <> invalid and content.metadata <> invalid then
  title = content.metadata.title
end if

' ALSO SAFE — using the ?. operator (Roku OS 9.2+)
title = content?.metadata?.title
```

---

## Interface field types — quick reference

| Type | BrightScript equivalent | Use for |
|------|------------------------|---------|
| `string` | String | Text, IDs, URLs |
| `integer` | Integer | Counts, indices |
| `float` | Float | Dimensions, progress |
| `boolean` | Boolean | Flags, toggles |
| `array` | roArray | Lists of primitives |
| `assocarray` | roAssociativeArray | Structured data payloads |
| `node` | roSGNode | References to other nodes |
| `color` | Integer (0xRRGGBBAA) | Colour values |
| `time` | roDateTime | Timestamps |

Always declare explicit types. Never use `type="node"` as a lazy catch-all for
assocarray payloads.

---

## Common layout nodes (SceneGraph standard library)

| Node | Use |
|------|-----|
| `Group` | Invisible container, no background |
| `Rectangle` | Coloured/backgrounded container |
| `Label` | Single or multi-line text |
| `Poster` | Image from URI |
| `BusySpinner` | Loading indicator |
| `MarkupGrid` | Grid of cells |
| `RowList` | Horizontal rows of cells |
| `ButtonGroup` | Row of buttons |
| `Dialog` | Modal overlay |
| `PinDialog` | PIN entry overlay |

---

## Focus handling

SceneGraph uses a single focus chain. Rules:
- Only one node is focused at a time
- Call `node.setFocus(true)` to move focus
- Handle `focusState` field via observer to react to gaining/losing focus:
  ```brightscript
  m.top.observeFieldScoped("focusState", "onFocusChange")

  sub onFocusChange(event as object)
    focused = event.getData() = 2  ' 2 = focused, 0 = unfocused
    m.background.color = focused ? "0x1A6BB5FF" : "0x00000000"
  end sub
  ```

---

## Key press handling

Override `onKeyEvent` in any component that needs to handle remote presses:
```brightscript
function onKeyEvent(key as string, press as boolean) as boolean
  if press then
    if key = "OK" then
      ' handle OK press
      return true   ' consumed — stop propagation
    else if key = "back" then
      ' handle back press
      return true
    end if
  end if
  return false  ' not consumed — propagate up
end function
```

Return `true` to consume the event, `false` to let it propagate.
