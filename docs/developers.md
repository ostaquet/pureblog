# Pureblog : Developer's README

## Developer's Toolset

Pureblog is written in Python 3.13+. There are plenty of scripts to ease your life based on Make.

At the root of the project, you will find some useful Make targets:

```sh
make build    # Build the site (creates venv automatically)
make serve    # Build and start a local server on port 8000
make test     # Run the unit tests
make lint     # Run flake8, mypy (strict), and bandit on src/
make e2e      # Build a Docker image and run Playwright end-to-end tests
make clean    # Remove the build directory and virtual environments
make deploy   # Deploy to the environment configured through Firebase
```

## Agentic development

This project supports Claude Code and Opencode for agentic development. Details can be found in the respective directories `.claude` and `.opencode`.

In order to avoid giving all access to the local machine, the project offers safe-setup to run the agents in a sandboxed container. The documentation about the safe-setup is in [.claude/safe-setup/HACKING.md](../.claude/safe-setup/HACKING.md) and in [.opencode/safe-setup/HACKING.md](../.opencode/safe-setup/HACKING.md).

We believe that agentic development must be more structured than solely prompting and hoping for the best. This is why this project uses the concept of **Structured Micro-prompting**. The tasks are described in `.tasks/` folder with a clear status:

- `.tasks/todo`: Tasks to do for the agent under the form `9999-thing-todo.md`.
- `.tasks/done`: Tasks done.
- `.tasks/analysed`: If the task to do is too complex and required analysis.
- `.tasks/ideas`: Ideas of tasks for the future.

When starting the agent in its safe-setup, you can prompt:

- `Read the AGENTS.md`
- `Implement next task`

The agent will follow the workflow of the tasks and iterate to provide code with the expected quality and documentation.

## Page templates

Put `$open_graph` and `$twitter_card` in the `<head>` of a custom page template
to insert Open Graph and X (Twitter) Card tags. The default template declares
the Open Graph namespace with `prefix="og: https://ogp.me/ns#"` on `<html>`.
Custom templates without these placeholders still build; the root redirect
generates its own head.

## Tests and quality

### Web font loading

The Lora Google Fonts stylesheet is preloaded and switched to a stylesheet
after the document starts rendering. This keeps the external font request out
of the critical rendering path while retaining the font when JavaScript is
available. A `noscript` stylesheet fallback is included for clients without
JavaScript.

### Linter and SAST

The project uses:

- flake8 for code style
- mypy for type checking (strict mode)
- bandit for security checking

`make lint` runs the linters.

### Unit tests

Unit tests are wrtten with `pytest` framework. The unit tests lives next to the source code in `src/`.

`make test` runs the unit tests.

### End-to-end tests

`make e2e` runs the end-to-end tests with Playwright (lives in `e2e/`)

1. It builds a Docker image based on the official Playwright Python image. The `PLAYWRIGHT_VERSION` build argument keeps the Python package and the bundled browsers on the same version.
2. It produces the static test site inside the container.
3. It serves it on port 8000.
4. It runs the Playwright test suite defined in `e2e/test_e2e.py` against it.

The objective of the E2E tests is to ensure that the overal functionning of the application is working correctly. All specific cases are handled in the unit tests.

This target requires a working Docker daemon. It runs in a container to have a fully clean environment and ensure that the end users have no issues to build their website.

Unit tests (`make test`) do not depend on Docker and remain the fast feedback loop for development.

The end-to-end tests are performed on a dedicated configuration which lives in `e2e/e2e_test_pureblog/`. It could be useful to test manually the E2E test Pureblog. To do so:

- Ensure that you're in the venv `make venv`
- Activate the venv `source .venv_local/bin/activate`
- Build the website with `python3 src/main.py --config e2e/e2e_test_pureblog/config/config.yml`.
- Go into the built website `cd e2e/e2e_test_pureblog/build`
- Serve it on 8000 `python3 -m http.server 8000`
- Open the web browser on http://localhost:8000

## Deployment

Pureblog is setup to be deployed easily on Firebase Hosting. Considering that the blog engine is fully static, it costs nothing to be hosted on a Spark plan.

In order to deploy on your own Firebase hosting:

1. Create a Firebase project on https://console.firebase.google.com
2. Add Hosting
3. Install tools on your computer `npm `
4. Update the file `.firebaserc` with your own project name (replace `pureblog-e61c4`)
5. Perform a `make deploy`

Follow the instructions in Firebase console to setup a custom domain name and don't forget to update the `site_url` in the `config/config.yml`.

Firebase Hosting returns a permanent rewrite from `/` to `/en/` before serving any static HTML. If you change the first language in `languages.codes`, update the rewrite destination in `firebase.json` to match. The generated root HTML redirect is still used by static hosts without this rule.

## Analytics

Pureblog is using [GoatCounter](https://www.goatcounter.com/) to measure the traffic. GoatCounter is an open source web analytics platform available as a free donation-supported hosted service or self-hosted app. It aims to offer easy to use and meaningful privacy-friendly web analytics as an alternative to Google Analytics or Matomo.

The analytics are available on https://pureblog-dev.goatcounter.com/.

## FAQ

### Why unit tests lives next to the code in `src/`?

It's an application, not a library. Nothing is published to PyPI, so _don't ship tests in the wheel_ doesn't apply.

`pyproject.toml` already sets `pythonpath = ["src"]` and the modules are flat (`from builder import ...`). Tests next to code make those imports trivial.

There is no single Python standard. Both layouts are idiomatic and defended by serious projects. The packaging community has a mild preference for a separate `tests/` folder, but only when paired with a `src/` layout that contains a real installable package — which is not the case here.
