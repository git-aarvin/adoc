# adoc

A single-file AsciiDoc to HTML converter written in [Blood](https://github.com/anomalyco/blood). It implements a subset of AsciiDoc.

## Install

Prebuilt binaries for Linux (x86-64, arm64) and macOS (arm64) are on the [releases page](https://github.com/git-aarvin/adoc/releases).

## Size and speed

<!-- benchmarks:start -->
| Converter | Runs on | Installed size | 0.4 kB file | 161 kB file |
| --- | --- | ---: | ---: | ---: |
| adoc | native | 283 kB | 0.9 ms | 2.5 ms |
| Asciidork 0.39.0 | native | 8.2 MB | 1.5 ms | 15.0 ms |
| Asciidoctor 2.0.20 | Ruby 3.2.3 | 787 kB | 91.8 ms | 282 ms |
| Asciidoctor.js 4.4.0 | Node.js 22.24.0 | 3.8 MB | 89.1 ms | 481 ms |
| AsciiDoc.py 10.2.1 | Python 3.12.3 | 859 kB | 82.0 ms | 3.05 s |

Measured for v0.1.0 on 2027-01-01 on Linux x86_64 (Intel(R) Xeon(R) Processor @ 2.10GHz). Times are median wall-clock time for one body-only conversion, including process startup (50 runs for the small file, 10 for the large). Sizes cover the converter and its library dependencies, **not** Ruby, Node.js, Python or system libraries. The converters do not support the same features: adoc implements a subset of AsciiDoc, and the benchmark uses only syntax that all of them accept. Reproduce with [`bench/`](bench/).
<!-- benchmarks:end -->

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
