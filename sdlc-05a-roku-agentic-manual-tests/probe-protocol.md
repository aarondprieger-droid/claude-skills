# Probe protocol

A probe is a temporary log line added to make a test expectation observable.
Probes exist only in an isolated copy and are provably removed at the end.

## 1. Decide what to probe

For each class A+ case, name the single fact to observe (for example "was a
lookup started", "does the stored name equal the id", "which branch ran").
Prefer the smallest signal that settles it: a boolean, an enum, a count.

## 2. Privacy first

Read the ticket and the test file's "must never appear in logs" rules. A probe
must **not** print anything on that list. Typical forbidden data: identifiers,
display names, tokens, URLs, response bodies, counts that reveal data size.
Allowed: booleans, `len()` of a string, enum branch names, a short hash.

If the only way to see a fact is to print forbidden data, do not probe. Report
the case as needing a human (QR scan, UI read) instead.

## 3. Format

One line per probe, using the repo's logger convention from the profile
(`conv.logger`) so it shows in the same console stream:

```
logger().info("AGENT_PROBE TC-4 nameIsId=" + (name = id).toStr())
```

Rules for the line:
- Contains the literal marker `AGENT_PROBE` and the case ID.
- Prints no forbidden data (section 2).
- Has no side effects: no assignments, no calls that change state. Compute into
  a local only if needed, and keep it inside the probe line.
- Sits at one place in code the ticket changed.
- Is guarded the same way the surrounding code is, so a probe cannot add a
  crash on an `invalid` value (use `Type()` or `isValid` checks).

## 4. Plan, approval, apply

1. Produce a probe plan table: case, file:line, line text, fact observed.
2. Show it to the user. Wait for approval.
3. Create the isolated copy **from the working tree** (it has the uncommitted
   change set under test):
   - On Windows with Git Bash, `rsync` may be missing. Use `cp -a` of the repo
     minus `.git`, `node_modules`, `out`, or `tar --exclude=...` piped into the
     destination.
   - Put it in the scratchpad or another temp directory outside the repo.
4. Apply probes only in the copy. Re-read each edited file to confirm it
   compiles in context (balanced `if`/`end if`, no stray characters).
5. Build and sideload from the copy. The build script locates the repo as the
   parent of its cwd, so run it from `<copy>/build`.
6. Confirm the probed build is the one running: the first probe line appears in
   the console once its code path runs. If it never appears when the path
   should have run, the probe or the build is wrong; do not judge the case.

## 5. Judge probed cases

- Tag the verdict `probed` in the report.
- Where feasible, run the case once more on the clean build and compare the
  non-probe evidence. Report any difference.
- A probe never turns an inconclusive case into a pass if the probed code
  could have changed the outcome (timing, ordering).

## 6. Removal (hard gate)

1. Delete the isolated copy.
2. Run `scripts/probe-scan.sh <real-tree>`. It must print `clean` and exit 0.
3. Build a clean package from the real tree and scan the zip with the same
   script. Ask before re-sideloading it, so the device does not keep the probed
   channel.
4. If the scan finds the marker anywhere, the run is **not done**. Remove it,
   and report where it came from.
5. Capture files in the scratchpad may contain the marker. That is expected
   and not a failure.

## 7. What a probe must never do

- Be added to the real working tree.
- Change behaviour, even slightly.
- Print forbidden data, even "just once".
- Be committed. (Nothing in this skill commits.)
- Survive into a package the user might ship.
