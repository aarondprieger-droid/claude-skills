## Before:

### TC-32 — Analytics `mvpdPartner` (AC-14)
**Setup:** Same as TC-31, proxy capturing the analytics requests (Adobe/Omniture or the analytics host in use), or the debug console if the analytics log is on (`enableTrackLog`).
**Steps:** Sign in, play content, find the analytics call with `mvpdPartner` (the prefixed key ends with `mvpdPartner`).
**Expected:** The value equals the provider ID from TC-30 for that provider (the expected partner), not `none`, not empty.
- [ ] Passed — providers: ___ ___
- [ ] Failed

### TC-33 — Persisted `Auth` and restore, `isAdobeAuth` (AC-14)
**Setup:** V2 build, signed in with a provider from TC-31.
**Steps:**
1. Restart the channel (full relaunch).
2. Check Home and Settings: signed in; scan the Contact Us QR.
3. Play TV-provider content.
4. Sign out. Restart. Confirm you are signed out.

**Expected:**
- After step 1 you stay signed in with the same name. Content plays (the stored provider is the Helios ID and the Syncbak URL still works).
- After step 4: signed out, `isAdobeAuth` is false (TV-provider-only content is locked, Settings offers "Sign in with Your TV Provider").
- Must not: a sign-in prompt after a restart, content locked while signed in, content unlocked while signed out.

- [ ] Passed
- [ ] Failed

---

## After

### TC-32 — Analytics `mvpdPartner` (AC-14)
**Setup:** Same as TC-31, proxy capturing the analytics requests (Adobe/Omniture or the analytics host in use), or the debug console if the analytics log is on (`enableTrackLog`).
**Steps:** Sign in, play content, find the analytics call with `mvpdPartner` (the prefixed key ends with `mvpdPartner`).
**Expected:** The value equals the provider ID from TC-30 for that provider (the expected partner), not `none`, not empty.
- [ ] Passed / [ ] Failed
- providers: ___ ___

### TC-33 — Persisted `Auth` and restore, `isAdobeAuth` (AC-14)
**Setup:** V2 build, signed in with a provider from TC-31.
**Steps:**
1. Restart the channel (full relaunch).
2. Check Home and Settings: signed in; scan the Contact Us QR.
3. Play TV-provider content.
4. Sign out. Restart. Confirm you are signed out.

**Expected:**
- After step 1 you stay signed in with the same name. Content plays (the stored provider is the Helios ID and the Syncbak URL still works).
  - [x] Passed / [ ] Failed
  - comment 1 blah blah blah blah blah blah
- After step 4: signed out, `isAdobeAuth` is false (TV-provider-only content is locked, Settings offers "Sign in with Your TV Provider").
  - [x] Passed / [ ] Failed
  - comment 2 blah blah blah blah blah blah
- Must not: a sign-in prompt after a restart, content locked while signed in, content unlocked while signed out.
  - [ ] Passed / [x] Failed
  - comment 3 blah blah blah blah blah blah

---