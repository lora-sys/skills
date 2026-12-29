# Test observable behavior

Check what callers can observe: return values, errors, state they can read back, and effects on other systems.

Try the existing test or the user action first. If the checks miss a specific failure, add a case beside the affected code. A new test framework, scoring system, corpus, or reporting pipeline requires an explicit user request.

Use two questions to decide whether to keep a test:

- Would it fail if the code returned the wrong value or sent the same request twice? Derive the expected result from the caller’s needs. Computing it with the code under test can hide the bug.
- Would it still pass if you renamed a helper or reordered internal calls without changing the result? Check the request the receiving service got.

Keep tests that pass both checks. Fix or remove the rest. For permission checks, exercise an allowed request and a denied one. Assert the error type the caller uses to decide what to do next.
