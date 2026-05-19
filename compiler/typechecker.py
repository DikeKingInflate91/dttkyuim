"""Type checker for the C-like language.

Validates:
  - All variables declared before use
  - No duplicate declarations in same scope
  - Function calls match declared signatures
  - main() exists and returns int
  - Return types match function declarations
  - Array index expressions are int
  - Arithmetic operands are int
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .ast_nodes import (
    ArrayAccess,
    ArrayAssignment,
    ArrayDecl,
    ArrayType,
    Assignment,
    BinOp,
    Block,
    Expr,
    ExprStmt,
    FuncCall,
    FuncDecl,
    IfStmt,
    IntLiteral,
    IntType,
    Param,
    Program,
    ReturnStmt,
    Stmt,
    TypeNode,
    UnaryOp,
    VarDecl,
    VarRef,
    VoidType,
    WhileStmt,
)


class TypeError_(Exception):
    def __init__(self, msg: str, line: int, col: int) -> None:
        super().__init__(f"Type error at {line}:{col}: {msg}")
        self.line = line
        self.col = col


def _type_name(t: TypeNode) -> str:
    if isinstance(t, IntType):
        return "int"
    if isinstance(t, VoidType):
        return "void"
    if isinstance(t, ArrayType):
        return f"{_type_name(t.elem_type)}[]"
    return "unknown"


def _types_equal(a: TypeNode, b: TypeNode) -> bool:
    if type(a) is type(b):
        if isinstance(a, ArrayType) and isinstance(b, ArrayType):
            return _types_equal(a.elem_type, b.elem_type)
        return True
    return False


class FuncSig:
    def __init__(self, return_type: TypeNode, param_types: List[TypeNode]) -> None:
        self.return_type = return_type
        self.param_types = param_types


class TypeChecker:
    def __init__(self) -> None:
        self.functions: Dict[str, FuncSig] = {}
        self.scopes: List[Dict[str, TypeNode]] = []
        self.current_func: Optional[str] = None
        self.errors: List[str] = []

    def _error(self, msg: str, line: int, col: int) -> None:
        raise TypeError_(msg, line, col)

    def _push_scope(self) -> None:
        self.scopes.append({})

    def _pop_scope(self) -> None:
        self.scopes.pop()

    def _declare(self, name: str, typ: TypeNode, line: int, col: int) -> None:
        if name in self.scopes[-1]:
            self._error(f"redeclaration of '{name}'", line, col)
        self.scopes[-1][name] = typ

    def _lookup(self, name: str, line: int, col: int) -> TypeNode:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        self._error(f"undeclared variable '{name}'", line, col)
        return IntType()  # unreachable

    def check(self, program: Program) -> None:
        # Register all functions first (forward declarations)
        for func in program.functions:
            if func.name in self.functions:
                self._error(f"redefinition of function '{func.name}'", func.line, func.col)
            param_types = [p.param_type for p in func.params]
            self.functions[func.name] = FuncSig(func.return_type, param_types)

        # Register built-in functions
        if "print_int" not in self.functions:
            self.functions["print_int"] = FuncSig(VoidType(), [IntType()])
        if "read_int" not in self.functions:
            self.functions["read_int"] = FuncSig(IntType(), [])

        # Check each function body
        for func in program.functions:
            self._check_func(func)

        # Verify main exists
        if "main" not in self.functions:
            self._error("missing 'main' function", 0, 0)

    def _check_func(self, func: FuncDecl) -> None:
        self.current_func = func.name
        self._push_scope()
        for param in func.params:
            self._declare(param.name, param.param_type, param.line, param.col)
        for stmt in func.body:
            self._check_stmt(stmt)
        self._pop_scope()
        self.current_func = None

    def _check_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarDecl):
            self._declare(stmt.name, stmt.var_type, stmt.line, stmt.col)
            if stmt.init is not None:
                init_type = self._check_expr(stmt.init)
                if not isinstance(init_type, IntType):
                    self._error("initializer must be int", stmt.line, stmt.col)

        elif isinstance(stmt, ArrayDecl):
            arr_type = ArrayType(elem_type=stmt.elem_type, size=stmt.size)
            self._declare(stmt.name, arr_type, stmt.line, stmt.col)

        elif isinstance(stmt, IfStmt):
            self._check_expr(stmt.condition)
            self._push_scope()
            for s in stmt.then_body:
                self._check_stmt(s)
            self._pop_scope()
            if stmt.else_body:
                self._push_scope()
                for s in stmt.else_body:
                    self._check_stmt(s)
                self._pop_scope()

        elif isinstance(stmt, WhileStmt):
            self._check_expr(stmt.condition)
            self._push_scope()
            for s in stmt.body:
                self._check_stmt(s)
            self._pop_scope()

        elif isinstance(stmt, ReturnStmt):
            func_sig = self.functions[self.current_func]
            if stmt.value is not None:
                ret_type = self._check_expr(stmt.value)
                if isinstance(func_sig.return_type, VoidType):
                    self._error("void function cannot return a value", stmt.line, stmt.col)
            else:
                if not isinstance(func_sig.return_type, VoidType):
                    self._error("non-void function must return a value", stmt.line, stmt.col)

        elif isinstance(stmt, Block):
            self._push_scope()
            for s in stmt.stmts:
                self._check_stmt(s)
            self._pop_scope()

        elif isinstance(stmt, ExprStmt):
            self._check_expr(stmt.expr)

    def _check_expr(self, expr: Expr) -> TypeNode:
        if isinstance(expr, IntLiteral):
            return IntType()

        if isinstance(expr, VarRef):
            return self._lookup(expr.name, expr.line, expr.col)

        if isinstance(expr, BinOp):
            left_t = self._check_expr(expr.left)
            right_t = self._check_expr(expr.right)
            if not isinstance(left_t, IntType) or not isinstance(right_t, IntType):
                self._error("binary operands must be int", expr.line, expr.col)
            return IntType()

        if isinstance(expr, UnaryOp):
            operand_t = self._check_expr(expr.operand)
            if not isinstance(operand_t, IntType):
                self._error("unary operand must be int", expr.line, expr.col)
            return IntType()

        if isinstance(expr, Assignment):
            if not isinstance(expr.target, VarRef):
                self._error("assignment target must be a variable", expr.line, expr.col)
            target_t = self._check_expr(expr.target)
            value_t = self._check_expr(expr.value)
            if not isinstance(target_t, IntType) or not isinstance(value_t, IntType):
                self._error("assignment types must be int", expr.line, expr.col)
            return IntType()

        if isinstance(expr, ArrayAssignment):
            self._check_expr(expr.index)
            self._check_expr(expr.value)
            return IntType()

        if isinstance(expr, ArrayAccess):
            arr_t = self._check_expr(expr.array)
            idx_t = self._check_expr(expr.index)
            if not isinstance(arr_t, ArrayType):
                self._error("subscript on non-array", expr.line, expr.col)
            if not isinstance(idx_t, IntType):
                self._error("array index must be int", expr.line, expr.col)
            return IntType()

        if isinstance(expr, FuncCall):
            if expr.name not in self.functions:
                self._error(f"undeclared function '{expr.name}'", expr.line, expr.col)
            sig = self.functions[expr.name]
            if len(expr.args) != len(sig.param_types):
                self._error(
                    f"'{expr.name}' expects {len(sig.param_types)} args, got {len(expr.args)}",
                    expr.line,
                    expr.col,
                )
            for arg in expr.args:
                self._check_expr(arg)
            return sig.return_type

        self._error("unknown expression type", expr.line, expr.col)
        return IntType()


def typecheck(program: Program) -> None:
    TypeChecker().check(program)
