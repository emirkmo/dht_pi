# Testing without a Raspberry Pi

Run from the repository root with Python 3.11+, uv, a C compiler and Python headers.

```sh
python3 -m unittest discover -s tests -v
uv run --no-project --with pyright==1.1.414 pyright
```

The tests simulate sensor responses and elapsed time. The installation test
builds a real wheel and replaces hardware acquisition. The binding test links
the CPython extension to a controlled C function. GPIO bit operations use an
in-memory register array with the compiler's shift sanitizer enabled.
These checks do not verify physical wiring or pulse timing.
