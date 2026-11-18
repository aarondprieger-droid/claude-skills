# Common BrightScript Mistakes — Self-Review Checklist

Run through this list during Step 3 (self-review) for every file generated.
Each item is a mistake that is easy to write and hard to spot in a diff.

---

## Render thread violations

### ❌ roUrlTransfer outside a Task node
```brightscript
' WRONG — blocks render thread, causes jank or watchdog kill
sub init()
  request = CreateObject("roUrlTransfer")
  request.SetUrl("https://api.example.com/data")
  response = request.GetToString()   ' BLOCKS
end sub
```
**Fix:** Move all network calls into a `Task` node's `run()` / `runCpuThread()`.

### ❌ ReadAsciiFile / WriteAsciiFile on render thread
Same issue — file I/O blocks. Move to a Task node.

---

## Observer mistakes

### ❌ observeField instead of observeFieldScoped
```brightscript
' WRONG — persists after component destroyed, causes leaks
m.top.observeField("content", "onContentChange")
```
```brightscript
' CORRECT
m.top.observeFieldScoped("content", "onContentChange")
```

### ❌ Observer registered before node reference is cached
```brightscript
sub init()
  m.top.observeFieldScoped("content", "onContentChange")  ' WRONG ORDER
  m.titleLabel = m.top.findNode("titleLabel")
end sub
```
```brightscript
sub init()
  m.titleLabel = m.top.findNode("titleLabel")             ' references first
  m.top.observeFieldScoped("content", "onContentChange")  ' observers last
end sub
```

### ❌ Missing getData() guard
```brightscript
sub onContentChange(event as object)
  content = event.getData()
  m.titleLabel.text = content.title  ' CRASH if content is invalid
end sub
```
```brightscript
sub onContentChange(event as object)
  content = event.getData()
  if content = invalid then return   ' guard
  m.titleLabel.text = content.title
end sub
```

---

## Node reference mistakes

### ❌ findNode() called inside a handler
```brightscript
sub onContentChange(event as object)
  label = m.top.findNode("titleLabel")  ' WRONG — walks tree on every call
  label.text = event.getData().title
end sub
```
```brightscript
' CORRECT — cache in init(), use m. reference in handler
sub init()
  m.titleLabel = m.top.findNode("titleLabel")
end sub

sub onContentChange(event as object)
  content = event.getData()
  if content = invalid then return
  m.titleLabel.text = content.title
end sub
```

### ❌ findNode() returns invalid — not checked
If a node `id` doesn't match exactly (case-sensitive), `findNode()` returns
`invalid`. Accessing a field on `invalid` crashes.
```brightscript
m.titleLabel = m.top.findNode("TitleLabel")  ' WRONG — id is "titleLabel"
```
Always match the `id` in the `.xml` exactly, character for character.

---

## Task node mistakes

### ❌ control = "RUN" before observers are set
```brightscript
m.fetchTask.control = "RUN"  ' WRONG — task may complete before observers register
m.fetchTask.observeFieldScoped("result", "onFetchResult")
```
```brightscript
' CORRECT — observe first, then run
m.fetchTask.observeFieldScoped("result", "onFetchResult")
m.fetchTask.control = "RUN"
```

### ❌ Reading task input fields inside run() after mutation
Task input fields are copied to the task thread at `control = "RUN"`. Setting
them after that has no effect on the running task.

### ❌ Missing error field on Task node
Every Task node must declare both a `result` field and an `error` field. Callers
always need a way to distinguish success from failure.

---

## XML mistakes

### ❌ Missing type on interface field
```xml
<!-- WRONG — untyped field -->
<field id="content" onChange="onContentChange"/>
```
```xml
<!-- CORRECT -->
<field id="content" type="assocarray" onChange="onContentChange"/>
```

### ❌ Wrong script URI format
```xml
<!-- WRONG — missing pkg:/ prefix, relative path, or a path that doesn't exist on disk -->
<script type="text/brightscript" uri="homeScreen.brs"/>
<script type="text/brightscript" uri="/components/views/screens/homeScreen.brs"/>
<script type="text/brightscript" uri="pkg:/source/homeScreen.brs"/>  <!-- file actually lives beside the .xml -->
```
```xml
<!-- CORRECT — absolute pkg:/ URI matching the real file location -->
<script type="text/brightscript" uri="pkg:/components/views/screens/homeScreen.brs"/>
```
Check every URI against the file system (`ls` the path minus `pkg:/`).
Match the casing exactly as it is on disk. File-name casing differs between
repos (`profile → conv.file_naming`), and a Windows checkout won't flag a
mismatch.

### ❌ onChange on an output field
Adding `onChange` to a field the component itself writes causes a feedback
loop — writing the field triggers the observer, which may write the field again.

---

## Scope / variable mistakes

### ❌ Shadowing m. references with local variables
```brightscript
sub onContentChange(event as object)
  titleLabel = event.getData().title  ' WRONG — shadows nothing but confuses
  m.titleLabel.text = titleLabel
end sub
```
Use distinct names: `titleText`, `newTitle`, etc.

### ❌ Unintentional global scope
In BrightScript, variables declared at the top level of a `.brs` file (outside
any `sub` or `function`) are global. This is almost never intentional in
component logic files. Keep all state in `m.` or local variables.

### ❌ Integer vs float confusion
BrightScript has strict typing. `5 / 2 = 2` (integer division). Use `5.0 / 2`
or `5 / 2.0` for float results. Watch for this in layout calculations.

---

## Colour / position values

### ❌ 6-digit hex colour
```brightscript
m.background.color = "0xFFFFFF"  ' WRONG — missing alpha channel
```
```brightscript
m.background.color = "0xFFFFFFFF"  ' CORRECT — RRGGBBAA
```

### ❌ Negative translation
Roku's coordinate space starts at [0,0] top-left. Negative translations push
elements off-screen. Verify all `translation` values are ≥ [0,0] unless
intentionally hiding an element.
