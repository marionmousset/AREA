# Service discovery: `GET /about.json`

Machine-readable description of every Service, Action and REAction the server offers.
Clients build their catalogue from it and never hard-code it.
It is generated at startup from the node registry (`server/app/engine/nodes/__init__.py`),
so it always matches what the server can actually run.

## Example

```json
{
  "schema_version": 1,
  "services": [
    {
      "id": "weather",
      "oauth": false,
      "actions": [
        {
          "type": "weather.temperature_above",
          "description": "Triggers when the temperature in a city goes above a threshold.",
          "params": {
            "type": "object",
            "properties": {
              "city": { "type": "string" },
              "threshold": { "type": "number" }
            },
            "required": ["city", "threshold"]
          },
          "outputs": ["city", "temperature"]
        }
      ],
      "reactions": []
    }
  ]
}
```

## Fields

| Field | Description |
|---|---|
| `schema_version` | Version of this document's format. Clients must check it. |
| `services[].id` | Service id, same as the `services` table (`calendar`, `github`...). |
| `services[].oauth` | `true` if the user must connect an account for this service (OAuth: Google, Microsoft, GitHub...), `false` otherwise (e.g. weather). Read from the server's OAuth config, so it matches what the server actually does. |
| `services[].actions` / `reactions` | Nodes of that service. A service with no node is not listed. |
| `type` | Unique node id, `<service>.<name>`. Stored in workflows: never changes once released. |
| `description` | Human-readable sentence shown to users. |
| `params` | [JSON Schema](https://json-schema.org/) of the parameters the user configures. Clients generate their forms from it. |
| `outputs` | Keys the node publishes, usable in later nodes as `{{ trigger.<key> }}`. |


Services are sorted by `id`, so the document is stable and diffable.

## Versioning

- Adding a node, a service, or an optional field: **same version**. Clients must ignore unknown fields.
- Renaming or removing a field, or changing its meaning: **increment `schema_version`**
  (`ABOUT_SCHEMA_VERSION` in `server/app/schemas/about.py`) and update this document.