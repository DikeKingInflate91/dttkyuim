"""AST node definitions for the C-like language.

Every node carries source location (line, col) for error reporting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

@dataclass
class TypeNode:
    line: int = 0
    col: int = 0


@dataclass
class IntType(TypeNode):
    pass


@dataclass
class VoidType(TypeNode):
    pass


@dataclass
class ArrayType(TypeNode):
    elem_type: TypeNode = field(default_factory=IntType)
    size: int = 0  # 0 means unsized (parameter)


# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------

@dataclass
class Expr:
    line: int = 0
    col: int = 0


@dataclass
class IntLiteral(Expr):
    value: int = 0


@dataclass
class VarRef(Expr):
    name: str = ""


@dataclass
class ArrayAccess(Expr):
    array: Expr = field(default_factory=Expr)
    index: Expr = field(default_factory=Expr)


@dataclass
class BinOp(Expr):
    op: str = ""
    left: Expr = field(default_factory=Expr)
    right: Expr = field(default_factory=Expr)


@dataclass
class UnaryOp(Expr):
    op: str = ""
    operand: Expr = field(default_factory=Expr)


@dataclass
class FuncCall(Expr):
    name: str = ""
    args: List[Expr] = field(default_factory=list)


@dataclass
class Assignment(Expr):
    target: Expr = field(default_factory=Expr)
    value: Expr = field(default_factory=Expr)


@dataclass
class ArrayAssignment(Expr):
    array: Expr = field(default_factory=Expr)
    index: Expr = field(default_factory=Expr)
    value: Expr = field(default_factory=Expr)


# ---------------------------------------------------------------------------
# Statements
# ---------------------------------------------------------------------------

@dataclass
class Stmt:
    line: int = 0
    col: int = 0


@dataclass
class ExprStmt(Stmt):
    expr: Expr = field(default_factory=Expr)


@dataclass
class VarDecl(Stmt):
    var_type: TypeNode = field(default_factory=IntType)
    name: str = ""
    init: Optional[Expr] = None


@dataclass
class ArrayDecl(Stmt):
    elem_type: TypeNode = field(default_factory=IntType)
    name: str = ""
    size: int = 0


@dataclass
class IfStmt(Stmt):
    condition: Expr = field(default_factory=Expr)
    then_body: List[Stmt] = field(default_factory=list)
    else_body: List[Stmt] = field(default_factory=list)


@dataclass
class WhileStmt(Stmt):
    condition: Expr = field(default_factory=Expr)
    body: List[Stmt] = field(default_factory=list)


@dataclass
class ReturnStmt(Stmt):
    value: Optional[Expr] = None


@dataclass
class Block(Stmt):
    stmts: List[Stmt] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Top-level
# ---------------------------------------------------------------------------

@dataclass
class Param:
    param_type: TypeNode = field(default_factory=IntType)
    name: str = ""
    line: int = 0
    col: int = 0


@dataclass
class FuncDecl:
    return_type: TypeNode = field(default_factory=IntType)
    name: str = ""
    params: List[Param] = field(default_factory=list)
    body: List[Stmt] = field(default_factory=list)
    line: int = 0
    col: int = 0


@dataclass
class Program:
    functions: List[FuncDecl] = field(default_factory=list)
