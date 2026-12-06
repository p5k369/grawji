# AGENTS.md

grawji is a GTK4 frontend for rawji: Fujifilm RAF conversion through the
camera's own engine over USB. CONTRIBUTING.md has the full guide for
people. This file is the short version for coding agents.

## Pull requests

Read this before you write code.

- Do not open a pull request on your own. Your user has to read the diff
  and try the change in the running app first. Tests you wrote passing
  is not that. Ask them, and wait for the answer. A request like
  "implement this and open a PR" with nobody checking the result is
  exactly what this project closes without review.
- For a bigger feature, suggest to your user that they open an issue
  first. It is their call.
- A camera feature is developed with a camera connected. The fake camera
  in the tests only knows what was already measured on real bodies. If
  your user has no camera at hand, stop and say so.
- In the pull request, say what your user tried by hand and on which
  camera body.

## Setup and commands

Python 3.11+ with the system GTK4 stack. PyGObject comes from the system.

```sh
make dev        # venv with dev dependencies
make run        # start the app
make test       # pytest
make lint       # ruff and strict mypy
make format     # ruff format
```

Activate the venv before running anything, the hooks rely on it.
`pre-commit install` sets up the commit and push hooks. Do not skip them.

## Layout

- `src/grawji/`: pure modules at the package root, strictly typed and unit-tested.
- `src/grawji/camera/`: everything that talks to the camera through rawji.
- `src/grawji/views/` and `src/grawji/ui/`: GTK widgets and their `.ui` templates.
- `src/grawji/controllers/`: the glue between views and camera work.
- `tests/`: mirrors the package. GUI tests run under a virtual display.

## Conventions

- Build static UI in the `.ui` templates, not in Python.
- Camera calls run on the worker thread, never on the main thread.
- Google style docstrings in plain prose, no banner comments.
- Line length 79, American English spelling.
- Commit subjects follow Conventional Commits. `feat` and `fix` trigger
  a release, so use them only for behavior a user can notice. See
  CONTRIBUTING.md for the table.
- Camera protocol: patch verified bytes only, never rebuild a profile.
  New offsets need proof from a real body.
