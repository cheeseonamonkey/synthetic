# synthetic

Synthetic provider for A0 Lite, running on [a0-llm-wiring](https://github.com/cheeseonamonkey/a0-llm-wiring) — installing this brings the wiring along.

Synthetic's prices come as strings of dollars per token, with "0" for the free models — so a free model and an unknown price look the same until somebody parses them properly. The plugin does that by exact ID before anything is sent. A model that's gone or can't be verified is refused, not guessed at.

Needs A0 Lite 0.19 or newer.

```sh
a0lite plugins install -y cheeseonamonkey/synthetic
```

Set `SYNTHETIC_API_KEY`, then pick the `synthetic` provider and a model. `/reload` if a session is already running.

![](https://cheeseonamonkey.goatcounter.com/count?p=/readme/synthetic)
