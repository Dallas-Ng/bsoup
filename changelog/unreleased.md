# Unreleased

## Changed

- Parse HTML and XML, print XML and prettified HTML, extract text, and run CSS selectors faster with less memory (packed 8-byte attribute cells, fast `:scope >` and simple selector walks, direct XML leaf printing, `Vec<u8>` output sinks, and faster whitespace/entity handling).
- The package takes a third less space, 650 KB instead of 1 MB, and the programs that use it are smaller too. The tables
  of entities and encodings are packed, and the tests of the public calls are no longer installed with it.
