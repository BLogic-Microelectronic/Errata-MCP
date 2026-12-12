# errata-guard

Machine-readable microcontroller **silicon errata** (chip bugs the vendor has
officially acknowledged), served to AI coding agents over the
[Model Context Protocol](https://modelcontextprotocol.io).

Before an agent writes code such as "set up the ADC with DMA on an STM32F407",
it asks errata-guard which known errata affect that chip, revision and
peripheral, and gets a short, structured list with workarounds and links to the
vendor documents.

> Status: early development (phase 1: STM32F405/407 and ESP32). Not usable yet.

- Schema: [`schema/`](schema/README.md)
- Core interface for extensions: [`INTERFACE.md`](INTERFACE.md)

## Development

```sh
uv sync
uv run errata-guard-validate data tests/fixtures/data   # schema + cross-file checks
uv run pytest
```

CI runs both on every pull request.

## License

Code: [Apache-2.0](LICENSE). Data under `data/`: [CC BY 4.0](data/LICENSE).
