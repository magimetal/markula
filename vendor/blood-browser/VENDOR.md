# Blood Browser parser

`bbdom` is Markula’s internal UTF-8 parser. It combines parts of `pkg/base`, `pkg/dom` and `pkg/html` from [Blood Browser at b19ecb0](https://github.com/context-dot-dev/blood-browser/tree/b19ecb0e0e1c3501ef0f910569a9e6e826faf8fb/pkg) under its [MIT license](LICENSE).

Markula uses [Blood 0.0.30’s `html` package](https://github.com/anomalyco/blood/tree/v0.0.30/pkg/html) for character references and `bbdom` for tree building. Blood Browser’s original `html` namespace conflicts with the `html` package used by Blood’s HTTP client. The separate `bbdom` namespace lets applications import both Markula and HTTP.

## Local changes

- Keep the atom table, DOM operations, tokenizer and tree construction needed for a single UTF-8 document. Omit streaming, legacy encodings, script execution, XML and serialization.
- Adapt Blood Browser’s bounded node allocation hint for large UTF-8 inputs.
- Normalize line endings before tokenization and reject truncated trees, including when finalization exceeds the node limit.
- Use Blood’s `html.decode_entities_into` for text, RCDATA and attribute values. Keep raw script and style text intact. No duplicate entity tables.
- Adapt the merged types, ownership and vector operations to Blood 0.0.26.

When updating, compare the three source directories at the pinned commit. Keep the parser behind `bbdom.parse` and run the [workspace and package tests](../../README.md#tests). Check the development corpus against the previous CLI before changing parser behavior.
