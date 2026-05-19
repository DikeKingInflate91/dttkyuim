"""Compiler driver: source → tokens → AST → typecheck → x86-64 asm."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from .codegen import generate
from .lexer import LexerError, tokenize
from .parser import ParseError, parse
from .typechecker import TypeError_, typecheck


def compile_source(source: str, source_name: str = "<stdin>") -> str:
    tokens = tokenize(source)
    ast = parse(tokens)
    typecheck(ast)
    asm = generate(ast)
    return asm


def main() -> None:
    ap = argparse.ArgumentParser(description="C-like language compiler")
    ap.add_argument("input", help="Source file (.c)")
    ap.add_argument("-o", "--output", help="Output executable name")
    ap.add_argument("-S", "--asm-only", action="store_true", help="Emit assembly only")
    ap.add_argument("--keep-asm", action="store_true", help="Keep .asm file")
    args = ap.parse_args()

    source_path = Path(args.input)
    if not source_path.exists():
        print(f"error: file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    source = source_path.read_text()

    try:
        asm = compile_source(source, str(source_path))
    except (LexerError, ParseError, TypeError_) as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)

    stem = source_path.stem
    asm_path = source_path.with_suffix(".asm")
    obj_path = source_path.with_suffix(".o")
    exe_path = Path(args.output) if args.output else source_path.with_suffix("")

    asm_path.write_text(asm)

    if args.asm_only:
        print(f"Assembly written to {asm_path}")
        return

    # Assemble
    ret = subprocess.run(["nasm", "-f", "elf64", str(asm_path), "-o", str(obj_path)])
    if ret.returncode != 0:
        sys.exit(1)

    # Link
    ret = subprocess.run(["gcc", "-no-pie", str(obj_path), "-o", str(exe_path)])
    if ret.returncode != 0:
        sys.exit(1)

    # Cleanup
    obj_path.unlink(missing_ok=True)
    if not args.keep_asm:
        asm_path.unlink(missing_ok=True)

    print(f"Compiled to {exe_path}")


if __name__ == "__main__":
    main()
