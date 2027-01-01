# adoc

A single-file AsciiDoc to HTML converter written in [Blood](https://github.com/anomalyco/blood). It implements a subset of AsciiDoc.

## Install

Prebuilt binaries for Linux (x86-64, arm64) and macOS (arm64) are on the [releases page](https://github.com/git-aarvin/adoc/releases).

## Build

Requires Blood 0.0.30 and Clang 16 or later.

```sh
blood build adoc.main -o adoc --release
```

## Usage

```
usage: adoc [-f] [input.adoc [output.html]]
  -f  fragment only (no page shell or stylesheet)
```

With no input file, or with `-`, it reads standard input. With no output file, it writes to standard output.

```sh
./adoc examples/hello.adoc hello.html
./adoc -f < notes.adoc
```

## As a library

```sh
blood pkg add github:git-aarvin/adoc@v0.1.0 --caps Env,Fs,Stdio
```

The capabilities are needed by the bundled command-line `main`.

```blood
let page = adoc.convert(std.bytes.of_str("*hi*"), false) // true for a full page
```

## Supported syntax

- Document title, author, revision, attributes and `:toc:`
- Section headings with generated IDs, anchors, cross-references and footnotes
- Bold, italic, monospace, highlight, superscript, subscript, roles and line breaks
- Links, email links and images
- Ordered, unordered, description, check and callout lists
- Listing, literal, source, quote, verse, example, sidebar, collapsible, comment and passthrough blocks
- Admonitions and simple tables

Not supported: `include::`, conditional directives, and table cell spans or style specifiers.

## Security

**Do not use this to render untrusted input without sanitizing the output.** As in AsciiDoc, passthroughs (`+++text+++`, `++++` blocks and `[pass]`) emit raw HTML, including scripts. Filtering of `javascript:`, `vbscript:` and `data:` link URLs does not change that.

## Development

```sh
blood check
blood lint
blood test
```

## License

[0BSD](LICENSE)
