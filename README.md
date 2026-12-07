# Wirelith

Wirelith is a small plain-text language for low-fidelity wireframes: screens, layout, forms, tables, states, and click-through flows between screens. You write it in a markdown code fence, and a renderer turns it into a clean SVG or PNG.

> **Status: 0.x, unstable.** The language is at version 0.1, released in the tag `spec-v0.1`. The npm packages are published at 0.x, and anything may change before 1.0. The Python validator isn't on PyPI yet. [ROADMAP.md](ROADMAP.md) lists what has to happen before 1.0.

**Try it in your browser** at [play.wirelith.dev](https://play.wirelith.dev): write a source and see its problems and its rendering as you type. Everything runs in the page, and nothing you type is sent anywhere. The playground runs `@wirelith/core` from a recent commit of this repository, so it can be a little behind `main`.

## An example

```wirelith
wirelith 0.1

screen "Sign in" phone #signin
  h1 "Welcome back"
  input "Email" type=email placeholder="you@example.com"
  input "Password" type=password
  row justify=between
    checkbox "Remember me"
    link "Forgot password?" -> #reset
  button "Sign in" primary -> #home

screen "Reset password" phone #reset
  h1 "Reset your password"
  text "We'll email you a link."
  input "Email" type=email
  button "Send link" primary

screen "Home" phone #home
  h1 "Hello, Sam"
  empty "No messages yet"
    button "Write one" primary
```

![Three phone screens: Sign in, Reset password and Home, with arrows from "Forgot password?" to Reset password and from "Sign in" to Home](docs/readme-example.png)

The picture is drawn by the command-line tool from [docs/readme-example.wirelith](docs/readme-example.wirelith). CI draws it again in a container with no network and fails if it differs by a single byte.

**More examples are in the [gallery](docs/gallery.md):** dashboards, tables, flows with drawers and dialogs, and themes, each with its source.

## Principles

- **Learnable from one example.** Component names are the ones people guess, and there is one way to write each thing.
- **Independent.** It needs no account, no service and no particular app. Nothing makes a network request.
- **Safe to render.** A source can't load anything, run anything or add markup.
- **Deterministic.** Layout and text measurement are defined in the specification, so independent renderers agree.

## Install

You need Node.js 22 or newer.

```sh
npm install --global @wirelith/cli   # the wirelith command
npm install @wirelith/core           # the library, to use in code
```

To build everything from this repository instead, you also need pnpm 11:

```sh
git clone https://github.com/wirelith/wirelith.git
cd wirelith
pnpm install
pnpm run build
```

The Python validator needs Python 3.11 or newer and nothing else. See [ports/python](ports/python).

## Usage

### Command line

```sh
wirelith render designs.md --format png -o out   # every wirelith fence, one PNG each
wirelith render signin.wirelith                    # signin.svg next to it
wirelith check designs.md                          # diagnostics; exit 1 on errors
wirelith fmt --write signin.wirelith               # canonical form
wirelith extract out/designs-1.png                 # the source a picture carries
```

See [packages/cli](packages/cli) for every option.

### In code

```js
import { render, validate } from '@wirelith/core';

const { svg, diagnostics } = render(source); // svg is null when the source has errors
```

`@wirelith/core` has no dependencies and works anywhere JavaScript runs. `@wirelith/png` turns its SVG into a PNG. See [packages/core](packages/core) and [packages/png](packages/png).

### For AI agents

`wirelith-mcp` is a local Model Context Protocol server over standard input and output. It offers the whole language on one page, and tools to validate, render and convert sources. Install it with `npm install --global @wirelith/mcp`, then:

```json
{
  "mcpServers": {
    "wirelith": { "command": "wirelith-mcp" }
  }
}
```

An agent without MCP can read [spec/ai-spec.md](spec/ai-spec.md), or the output of `wirelith prompt`. See [packages/mcp](packages/mcp) and [skills/wirelith](skills/wirelith).

### Python

```sh
PYTHONPATH=ports/python/src python3 -m wirelith diagnostics < signin.wirelith
```

It parses and validates with the same diagnostics as core, and does not render.

## In this repository

| Path | What it is |
| --- | --- |
| [`spec/`](spec) | The language specification, version 0.1 (draft), the one-page version for AI agents, and the font-metrics and icon data |
| [`packages/core`](packages/core) | `@wirelith/core`: parser, validator, layout and SVG renderer |
| [`packages/png`](packages/png) | `@wirelith/png`: PNG output with bundled fonts |
| [`packages/cli`](packages/cli) | `@wirelith/cli`: the `wirelith` command |
| [`packages/mcp`](packages/mcp) | `@wirelith/mcp`: the MCP server |
| [`ports/python`](ports/python) | A parser and validator in pure Python |
| [`conformance/`](conformance) | The conformance suite every implementation can run |
| [`eval/`](eval) | The learnability eval: can a model write valid sources from the one-page spec? |
| [`acceptance/`](acceptance) | The independence test CI runs in a container with no network |
| [`rfcs/`](rfcs) | Proposals to change the language |

Other implementations are listed in [IMPLEMENTATIONS.md](IMPLEMENTATIONS.md), and tools that use Wirelith in [INTEGRATIONS.md](INTEGRATIONS.md).

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) first. It explains the project's ground rules, sign-off, and how to propose a change to the language. Please also read the [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem, see [SECURITY.md](SECURITY.md).

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Anyone may implement the specification, in any language, for any purpose, without permission. For use of the name, see [TRADEMARKS.md](TRADEMARKS.md).
