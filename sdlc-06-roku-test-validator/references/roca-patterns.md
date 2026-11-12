# roca Test Patterns

Reference for `sdlc-06-roku-test-validator` Step 2 — writing roca test files.
Covers test structure, the full assertion API, mocking strategies, and
patterns for testing observer handlers and Task node logic.

---

## Test suite structure

Every roca test file exports one `TestSuite__[Name]()` function that
registers individual test functions via `this.addTest()`:

```brightscript
function TestSuite__PlayerCardLogic() as object
  this = BaseTestSuite()
  this.Name = "PlayerCardLogic"

  this.addTest("onContentChange sets title label text",            test_onContentChange_setsTitle)
  this.addTest("onContentChange guards against invalid content",   test_onContentChange_invalidGuard)
  this.addTest("onContentChange guards against empty content",     test_onContentChange_emptyGuard)

  return this
end function
```

**Naming rules:**
- Suite function: `TestSuite__[ComponentName]` — must match this exact pattern
  for roca to discover it
- Test functions: `test_[descriptive_snake_case]` — must start with `test_`
- `addTest` first arg: human-readable description used in test output

---

## Assertion API

All assertions return a `string`. An empty string `""` means pass. Any
non-empty string is treated as the failure message and fails the test.

Always `return` the assertion result — a test function that returns nothing
is treated as passing regardless.

### Equality

```brightscript
' assertEqual(actual, expected, msg)
return m.assertEqual(result.title, "My Video", "title should match content")

' assertNotEqual(actual, expected, msg)
return m.assertNotEqual(result, invalid, "result should not be invalid")
```

### Boolean

```brightscript
' assertTrue(value, msg)
return m.assertTrue(result.isValid, "result should be valid")

' assertFalse(value, msg)
return m.assertFalse(result.isEmpty, "result should not be empty")
```

### Null / invalid checks

```brightscript
' assertInvalid(value, msg)
return m.assertInvalid(result, "result should be invalid for empty input")

' assertNotInvalid(value, msg)  — alias: assertValid
return m.assertNotInvalid(result, "result should not be invalid")
```

### Type checks

```brightscript
' assertType(value, typeName, msg) — typeName is BrightScript type string
return m.assertType(result, "roAssociativeArray", "result should be an AA")
return m.assertType(count, "Integer", "count should be an integer")
```

### Chaining multiple assertions in one test

Only the first failing assertion stops the test. To check multiple things,
chain with a helper:

```brightscript
function test_onContentChange_populatesAllFields() as string
  content = { title: "My Video", thumbnailUrl: "https://ex.com/img.jpg", duration: 120 }
  node    = createMockNode()
  result  = processContent(content, node)

  msg = m.assertNotInvalid(result, "result should not be invalid")
  if msg <> "" then return msg

  msg = m.assertEqual(result.title, "My Video", "title mismatch")
  if msg <> "" then return msg

  msg = m.assertEqual(result.duration, 120, "duration mismatch")
  if msg <> "" then return msg

  return ""
end function
```

---

## Testing observer handlers

Observer handlers receive an `roSGNodeEvent`-like object. In roca, construct
a mock event AA with a `getData()` method stub:

```brightscript
function test_onContentChange_setsTitle() as string
  ' Arrange — build a mock event
  mockEvent = {
    getData: function() as object
      return { title: "Test Title", thumbnailUrl: "https://example.com/t.jpg" }
    end function
  }

  ' Build a mock component state (m. equivalent)
  mockM = {
    titleLabel: { text: "" },
    thumbnail:  { uri:  "" }
  }

  ' Act — call the handler directly, passing mock m. and event
  onContentChange(mockEvent, mockM)

  ' Assert
  msg = m.assertEqual(mockM.titleLabel.text, "Test Title", "title label should be set")
  if msg <> "" then return msg

  return m.assertEqual(mockM.thumbnail.uri, "https://example.com/t.jpg", "thumbnail uri should be set")
end function
```

**Note on handler signatures:** Standard roca test patterns call handlers as
plain functions. This requires the handlers in the source `.brs` to accept
their dependencies as parameters, OR the tests must be structured to call the
handler in the context of a mock scope. See the roca documentation for the
`@rokucommunity/roca` version installed in the project for the precise scoping
mechanism — it varies slightly between versions.

---

## Testing guard clauses

Every guard clause (`if x = invalid then return`) needs its own test to
confirm it does not crash and returns without side effects:

```brightscript
function test_onContentChange_invalidGuard() as string
  ' Arrange — event returns invalid
  mockEvent = {
    getData: function() as object
      return invalid
    end function
  }
  mockM = {
    titleLabel: { text: "original" }
  }

  ' Act — should return early without modifying state
  onContentChange(mockEvent, mockM)

  ' Assert — state should be unchanged
  return m.assertEqual(mockM.titleLabel.text, "original", "guard should prevent modification")
end function
```

---

## Testing Task node run() functions

Task node logic (the `run()` / `runCpuThread()` function) is pure BrightScript
and can be called directly in roca with mocked inputs:

```brightscript
function test_fetchContent_returnsResult() as string
  ' Arrange — mock the roUrlTransfer result
  ' roca stubs roUrlTransfer; configure the stub's response:
  mockResponse = FormatJson({ title: "Video", thumbnailUrl: "https://ex.com/t.jpg" })

  ' Build a mock task node (m.top equivalent)
  mockTop = {
    contentId: "abc123",
    result:    invalid,
    error:     ""
  }

  ' Act — call run() directly with mock top
  runWithMockTop(mockTop, mockResponse)

  ' Assert
  msg = m.assertNotInvalid(mockTop.result, "result should be populated")
  if msg <> "" then return msg

  return m.assertEqual(mockTop.result.title, "Video", "title should match response")
end function

function test_fetchContent_handlesParseError() as string
  mockTop = { contentId: "abc123", result: invalid, error: "" }

  ' Pass malformed JSON to trigger parse error
  runWithMockTop(mockTop, "NOT VALID JSON {{{")

  msg = m.assertInvalid(mockTop.result, "result should be invalid on parse error")
  if msg <> "" then return msg

  return m.assertNotEqual(mockTop.error, "", "error should be set on parse error")
end function
```

---

## Testing utility functions

Pure utility functions (no `m.top`, no node references) are the easiest to
test — call directly with inputs and assert outputs:

```brightscript
function test_formatDuration_formatsSeconds() as string
  result = formatDuration(125)
  return m.assertEqual(result, "2:05", "125 seconds should format as 2:05")
end function

function test_formatDuration_handlesZero() as string
  result = formatDuration(0)
  return m.assertEqual(result, "0:00", "zero seconds should format as 0:00")
end function

function test_formatDuration_handlesInvalid() as string
  result = formatDuration(invalid)
  return m.assertEqual(result, "", "invalid input should return empty string")
end function
```

---

## Edge case patterns

### Empty collection input

```brightscript
function test_onContentList_emptyArray() as string
  mockEvent = { getData: function() : return [] : end function }
  mockM = { grid: { content: invalid } }

  onContentListChange(mockEvent, mockM)

  ' Grid content should remain invalid (empty state, not crash)
  return m.assertInvalid(mockM.grid.content, "empty array should not populate grid")
end function
```

### Network error response

```brightscript
function test_fetchContent_networkError() as string
  mockTop = { contentId: "abc123", result: invalid, error: "" }

  ' Simulate empty response (network timeout / no body)
  runWithMockTop(mockTop, "")

  return m.assertNotEqual(mockTop.error, "", "network error should set error field")
end function
```

---

## What NOT to test in roca

These belong in the Manual QA section of the validation report:

- Visual rendering: label text appears at correct position on screen
- Focus behaviour: pressing Down moves focus to next item
- Key handling: pressing OK launches playback
- Platform font rendering: text truncates correctly at narrow widths
- Overscan / safe zone positioning
- Actual network requests against real APIs
- Device-specific performance (animation frame rate, startup time)
