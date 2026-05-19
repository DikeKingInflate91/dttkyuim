"""Lexer for a small C-like language.

Tokenizes source code into a stream of tokens for the parser.
Supports: integers, identifiers, keywords, operators, punctuation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum, auto
from typing import List


class TokenKind(Enum):
    # Literals
    INT_LIT = auto()

    # Identifier
    IDENT = auto()

    # Keywords
    KW_INT = auto()
    KW_IF = auto()
    KW_ELSE = auto()
    KW_WHILE = auto()
    KW_RETURN = auto()
    KW_VOID = auto()

    # Operators
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()
    ASSIGN = auto()
    EQ = auto()
    NEQ = auto()
    LT = auto()
    GT = auto()
    LE = auto()
    GE = auto()
    AND = auto()
    OR = auto()
    NOT = auto()

    # Punctuation
    LPAREN = auto()
    RPAREN = auto()
    LBRACE = auto()
    RBRACE = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    SEMICOLON = auto()
    COMMA = auto()

    # Special
    EOF = auto()


KEYWORDS = {
    "int": TokenKind.KW_INT,
    "if": TokenKind.KW_IF,
    "else": TokenKind.KW_ELSE,
    "while": TokenKind.KW_WHILE,
    "return": TokenKind.KW_RETURN,
    "void": TokenKind.KW_VOID,
}

TWO_CHAR_OPS = {
    "==": TokenKind.EQ,
    "!=": TokenKind.NEQ,
    "<=": TokenKind.LE,
    ">=": TokenKind.GE,
    "&&": TokenKind.AND,
    "||": TokenKind.OR,
}

ONE_CHAR_OPS = {
    "+": TokenKind.PLUS,
    "-": TokenKind.MINUS,
    "*": TokenKind.STAR,
    "/": TokenKind.SLASH,
    "%": TokenKind.PERCENT,
    "=": TokenKind.ASSIGN,
    "<": TokenKind.LT,
    ">": TokenKind.GT,
    "!": TokenKind.NOT,
    "(": TokenKind.LPAREN,
    ")": TokenKind.RPAREN,
    "{": TokenKind.LBRACE,
    "}": TokenKind.RBRACE,
    "[": TokenKind.LBRACKET,
    "]": TokenKind.RBRACKET,
    ";": TokenKind.SEMICOLON,
    ",": TokenKind.COMMA,
}


@dataclass
class Token:
    kind: TokenKind
    value: str
    line: int
    col: int

    def __repr__(self) -> str:
        return f"Token({self.kind.name}, {self.value!r}, {self.line}:{self.col})"


class LexerError(Exception):
    def __init__(self, msg: str, line: int, col: int) -> None:
        super().__init__(f"Lexer error at {line}:{col}: {msg}")
        self.line = line
        self.col = col


def tokenize(source: str) -> List[Token]:
    tokens: List[Token] = []
    i = 0
    line = 1
    col = 1

    while i < len(source):
        ch = source[i]

        # Whitespace
        if ch in " \t\r":
            i += 1
            col += 1
            continue
        if ch == "\n":
            i += 1
            line += 1
            col = 1
            continue

        # Single-line comments
        if ch == "/" and i + 1 < len(source) and source[i + 1] == "/":
            while i < len(source) and source[i] != "\n":
                i += 1
            continue

        # Multi-line comments
        if ch == "/" and i + 1 < len(source) and source[i + 1] == "*":
            start_line, start_col = line, col
            i += 2
            col += 2
            while i + 1 < len(source) and not (source[i] == "*" and source[i + 1] == "/"):
                if source[i] == "\n":
                    line += 1
                    col = 1
                else:
                    col += 1
                i += 1
            if i + 1 >= len(source):
                raise LexerError("unterminated comment", start_line, start_col)
            i += 2
            col += 2
            continue

        # Integer literals
        if ch.isdigit():
            start_col = col
            num_str = ""
            while i < len(source) and source[i].isdigit():
                num_str += source[i]
                i += 1
                col += 1
            tokens.append(Token(TokenKind.INT_LIT, num_str, line, start_col))
            continue

        # Identifiers and keywords
        if ch.isalpha() or ch == "_":
            start_col = col
            ident = ""
            while i < len(source) and (source[i].isalnum() or source[i] == "_"):
                ident += source[i]
                i += 1
                col += 1
            kind = KEYWORDS.get(ident, TokenKind.IDENT)
            tokens.append(Token(kind, ident, line, start_col))
            continue

        # Two-character operators
        if i + 1 < len(source):
            two = source[i : i + 2]
            if two in TWO_CHAR_OPS:
                tokens.append(Token(TWO_CHAR_OPS[two], two, line, col))
                i += 2
                col += 2
                continue

        # Single-character operators and punctuation
        if ch in ONE_CHAR_OPS:
            tokens.append(Token(ONE_CHAR_OPS[ch], ch, line, col))
            i += 1
            col += 1
            continue

        raise LexerError(f"unexpected character {ch!r}", line, col)

    tokens.append(Token(TokenKind.EOF, "", line, col))
    return tokens
