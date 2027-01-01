#!/bin/sh
# Installs the converters that adoc is compared against into the given directory.
# Versions are pinned so that a change in the numbers can be traced to a cause.
set -eu
dir=${1:?usage: install.sh DIR}

gem install --no-document --install-dir "$dir/ruby" asciidoctor -v 2.0.26
npm install --prefix "$dir/node" --no-audit --no-fund asciidoctor@4.4.0
python3 -m pip install --no-compile --target "$dir/python" asciidoc==10.2.1
cargo install asciidork-cli --version 0.39.0 --locked --root "$dir/rust"
