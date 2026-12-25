# Unreleased

## Changed

- Parse HTML and XML, print XML and prettified HTML, extract text, and run CSS selectors faster with less memory (packed 8-byte attribute cells, fast `:scope >` and simple selector walks, direct XML leaf printing, `Vec<u8>` output sinks, and faster whitespace/entity handling).
