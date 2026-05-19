# dttkyuim — A Small C-like Language Compiler

A complete compiler written in Python that compiles a small C-like language to x86-64 assembly. Produces working executables on Linux.

## Language Features

- Integer variables and arithmetic (`+`, `-`, `*`, `/`, `%`)
- Comparison and logical operators (`==`, `!=`, `<`, `>`, `<=`, `>=`, `&&`, `||`, `!`)
- `if`/`else` statements
- `while` loops
- Functions with parameters and return values
- Arrays (declaration, indexing, passing to functions)
- Single-line (`//`) and multi-line (`/* */`) comments

## Compiler Architecture

```
Source Code → Lexer → Tokens → Parser → AST → Type Checker → Code Generator → x86-64 Assembly
```

| Component | File | Description |
|-----------|------|-------------|
| Lexer | `compiler/lexer.py` | Tokenizes source into a stream of tokens |
| AST | `compiler/ast_nodes.py` | Dataclass-based AST node definitions |
| Parser | `compiler/parser.py` | Recursive-descent parser producing an AST |
| Type Checker | `compiler/typechecker.py` | Validates types, scoping, and function signatures |
| Code Generator | `compiler/codegen.py` | Emits x86-64 NASM assembly (System V ABI) |
| Driver | `compiler/main.py` | CLI entry point: compile, assemble, and link |

## Requirements

- Python 3.10+
- NASM (assembler)
- GCC (linker)
- Linux x86-64

```bash
sudo apt-get install nasm gcc
```

## Usage

```bash
# Compile a source file to an executable
python3 -m compiler tests/factorial.c -o factorial

# Run it
./factorial

# Emit assembly only
python3 -m compiler tests/factorial.c -S

# Keep the .asm file alongside the executable
python3 -m compiler tests/factorial.c -o factorial --keep-asm
```

## Built-in Functions

| Function | Signature | Description |
|----------|-----------|-------------|
| `print_int` | `void print_int(int n)` | Prints an integer followed by a newline |
| `read_int` | `int read_int()` | Reads an integer from stdin |

## Example Programs

### Factorial (`tests/factorial.c`)

Computes n! using both iterative and recursive implementations for n = 0..10.

### Fibonacci (`tests/fibonacci.c`)

Computes Fibonacci numbers using three approaches:
- Iterative (loop with two variables)
- Recursive
- Array-based (dynamic programming)

## Running Tests

```bash
bash tests/run_tests.sh
```

## Grammar

```
program      ::= func_decl*
func_decl    ::= type IDENT '(' params ')' '{' stmt* '}'
type         ::= 'int' | 'void'
stmt         ::= var_decl | array_decl | if_stmt | while_stmt | return_stmt | expr_stmt | block
var_decl     ::= 'int' IDENT ('=' expr)? ';'
array_decl   ::= 'int' IDENT '[' INT ']' ';'
if_stmt      ::= 'if' '(' expr ')' block ('else' block)?
while_stmt   ::= 'while' '(' expr ')' block
return_stmt  ::= 'return' expr? ';'
expr         ::= assignment
assignment   ::= or_expr ('=' assignment)?
or_expr      ::= and_expr ('||' and_expr)*
and_expr     ::= equality ('&&' equality)*
equality     ::= comparison (('=='|'!=') comparison)*
comparison   ::= additive (('<'|'>'|'<='|'>=') additive)*
additive     ::= multiplicative (('+'|'-') multiplicative)*
multiplicative ::= unary (('*'|'/'|'%') unary)*
unary        ::= ('-'|'!') unary | postfix
postfix      ::= primary ('[' expr ']' | '(' args ')')*
primary      ::= INT | IDENT | '(' expr ')'
```
