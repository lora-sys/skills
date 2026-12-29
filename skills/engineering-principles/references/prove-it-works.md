# Prove It Works

Verify every output by checking the real thing directly: run the feature, read the actual value, inspect the diff. Proxies (file mtimes, self-reports, cached output, "it compiles") do not count. When a check fails, suspect the observation method before the system.

Use an existing command or run the user action directly. Keep one-off checks in a temporary directory and remove them after use. If the existing tests missed a specific failure, add the smallest example that catches it beside the affected code.
