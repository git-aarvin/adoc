# adoc

A single-file AsciiDoc to HTML fragment converter written in [Blood](https://github.com/anomalyco/blood). It implements a subset of AsciiDoc.

## Install

Prebuilt binaries for Linux (x86-64, arm64) and macOS (arm64) are on the [releases page](https://github.com/git-aarvin/adoc/releases).

## Size, speed and memory

<!-- benchmarks:start -->
| Converter | Runs on | Installed size | 0.4 kB file | 161 kB file | 0.4 kB peak memory | 161 kB peak memory |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| adoc | native | 240 kB | 0.8 ms | 2.3 ms | 2.0 MB | 3.0 MB |
| Asciidork 0.39.0 | native | 8.1 MB | 1.8 ms | 23.5 ms | 6.4 MB | 38.4 MB |
| Asciidoctor 2.0.26 | Ruby 3.2.3 | 1.1 MB | 108 ms | 340 ms | 28.4 MB | 44.8 MB |
| Asciidoctor.js 4.4.0 | Node.js 22.24.0 | 3.8 MB | 108 ms | 583 ms | 62.9 MB | 99.1 MB |
| AsciiDoc.py 10.2.1 | Python 3.12.3 | 859 kB | 102 ms | 3.52 s | 17.7 MB | 18.0 MB |

Measured for v0.2.0 on 2027-01-02 on Linux x86_64 (Intel(R) Xeon(R) Processor @ 2.10GHz). Times are median wall-clock time for one body-only conversion, including process startup (50 runs for the small file, 10 for the large). Peak memory is the median maximum resident set size of the whole process, runtime included, over the same number of runs. Sizes cover the converter and its library dependencies, **not** Ruby, Node.js, Python or system libraries. The converters do not support the same features: adoc implements a subset of AsciiDoc, and the benchmark uses only syntax that all of them accept. Reproduce with [`bench/`](bench/).
<!-- benchmarks:end -->

## Build

Requires Blood 0.0.30 and Clang 16 or later.

```sh
blood build adoc.main -o adoc --release
```

## Usage

```
adoc < input.adoc > output.html
```

It reads AsciiDoc from standard input and writes an HTML fragment to standard output: no page shell, stylesheet or document title heading. It takes no options or file arguments.

```sh
./adoc < examples/hello.adoc > hello.html
```

## As a library

```sh
blood pkg add github:git-aarvin/adoc@v0.2.0 --caps Stdio
```

The capability is needed by the bundled command-line `main`.

```blood
let html = adoc.convert(std.bytes.of_str("*hi*"))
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
