---
name: remote-dev
description: Install dependencies, run tests, or check services on a configured development host when the user explicitly requests remote work. Skip local tasks and production deployments.
disable-model-invocation: true
---

# Remote development

Keep work local unless the user explicitly asks to run it on a development host. A heavy workload does not authorize remote execution.

## Prepare

1. Find the local project root with Git. Ask for the source directory if it is not a Git working tree.
2. Read `local-targets.md` beside this installed skill. Match a target only to a project category the user stated. If the category or target is missing, ask and stop. Never infer it from the repository, name, or Git remote.
3. Check that the selected host is reachable and has the required tools, capacity, and permissions. If it cannot run the task, report the blocker. Do not switch hosts, provision resources, or copy credentials.
4. Preview the transfer before writing. Exclude `.git`, `.env*`, `local-targets.md`, local agent settings, dependencies, caches, and build output. Add project-specific exclusions. Stop if the preview shows an unexpected overwrite or deletion. Never use `--delete-excluded`.

## Verify on the development host

- Edit the source locally. Run the requested checks on the configured host. Skip the duplicate local test run.
- Choose install and test commands from the lockfile and project instructions. Start only the requested service. Do not use `sudo`, touch production hosts, or stop processes you did not start.
- If source changes are needed, make them locally, transfer again, and rerun the affected remote checks.
- Check the exit status and output of each command. Remove the temporary files you created for this check and stop its temporary processes.
- Report the target role, commands, and results. Identify any skipped or failed checks. Keep hostnames and connection details in the local configuration.

Keep passwords and private keys out of `local-targets.md` and command arguments. If the local target file is missing, do not invent SSH or transfer commands; ask the user to configure a target or use another explicitly authorized workflow.
