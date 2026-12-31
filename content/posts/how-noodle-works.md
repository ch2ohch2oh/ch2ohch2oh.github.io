---
title: how noodle works
date: 2026-12-30
---

[Noodle](https://github.com/poteto/noodle) runs a group of coding agents against a backlog. One scheduler agent plans, other worker agents do the work, and a plain Go loop starts them and merges the results. Both kinds of agent follow skills written in markdown.

```python
# MAIN LOOP (plain Go, no LLM)
while True:
    wait_for_file_change_or_timer()

    for worker in finished_workers() + parked_workers():
        if worker.failed:
            mark_failed(worker)
        elif approved(worker):      # by you, or automatically
            merge_to_main(worker)
        else:
            park_for_review(worker)

    write("mise.json", backlog, results)
    orders.merge(read_if_exists("orders-next.json"))

    if need_new_plan():
        start(SCHEDULER)
    for order in ready(orders):
        start(WORKER, order)

# SCHEDULER (Claude Code or Codex)
read("mise.json")
think("what should we work on next?")
write("orders-next.json")

# WORKER (same, each in its own git worktree)
edit_code()
run_tests()
git_commit()
```

That's the gist. Much of the remaining code deals with crashes, merge conflicts, and bad plans.

### The same idea with just codex

Obviously you don't need Go to run a swarm of agents. You can do it all in Codex, with a single prompt that coordinates the work.

Make a `swarm/` folder with `inbox/`, `tasks/`, and `notes.md`. Add `swarm/` and `.worktrees/` to `.gitignore` so agents don't commit them. Save this as `coordinator.md`:

```text
You are the coordinator. Do not write code yourself. Repeat:

1. Turn each file in swarm/inbox/ into a task in swarm/tasks/,
   then delete it.
2. Pick up to 3 tasks that don't touch the same files.
3. Start one subagent per task, each in its own git worktree
   under .worktrees/. It must test, commit, and report back.
4. Have a different subagent review each diff.
5. Merge approved work one branch at a time, testing each merge.
6. Update the task files. Put shared decisions in notes.md.

Stop when the inbox is empty and no tasks are left.
```

Run it:

```bash
codex exec --subagents --sandbox workspace-write \
  --add-dir "$PWD/.git" - < coordinator.md
```

Codex can't commit without that `--add-dir`, because its sandbox keeps `.git` read-only.

To add work while it runs, drop a file in the inbox:

```bash
echo "URGENT: login fails on Safari" > swarm/inbox/login.md
```

I haven't tested this much. The catch is that Noodle enforces its rules in code, while here they're only sentences in a prompt.
