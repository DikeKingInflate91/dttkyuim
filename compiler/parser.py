"""Recursive-descent parser for the C-like language.

Grammar (simplified):
    program      ::= func_decl*
    func_decl    ::= type IDENT '(' params ')' block
    params       ::= (param (',' param)*)?
    param        ::= type IDENT | type IDENT '[' ']'
    type         ::= 'int' | 'void'
    block        ::= '{' stmt* '}'
    stmt         ::= var_decl | array_decl | if_stmt | while_stmt
                    | return_stmt | expr_stmt
    var_decl     ::= 'int' IDENT ('=' expr)? ';'
    array_decl   ::= 'int' IDENT '[' INT ']' ';'
    if_stmt      ::= 'if' '(' expr ')' block ('else' block)?
    while_stmt   ::= 'while' '(' expr ')' block
    return_stmt  ::= 'return' expr? ';'
    expr_stmt    ::= expr ';'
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
"""

from __future__ import annotations

from typing import List, Optional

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
from .lexer import Token, TokenKind


class ParseError(Exception):
    def __init__(self, msg: str, token: Token) -> None:
        super().__init__(f"Parse error at {token.line}:{token.col}: {msg}")
        self.token = token


class Parser:
    def __init__(self, tokens: List[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    # ----- helpers ---------------------------------------------------------

    def _cur(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, kind: TokenKind) -> bool:
        return self._cur().kind == kind

    def _at_end(self) -> bool:
        return self._peek(TokenKind.EOF)

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _expect(self, kind: TokenKind) -> Token:
        tok = self._cur()
        if tok.kind != kind:
            raise ParseError(f"expected {kind.name}, got {tok.kind.name}", tok)
        return self._advance()

    # ----- top-level -------------------------------------------------------

    def parse(self) -> Program:
        funcs: List[FuncDecl] = []
        while not self._at_end():
            funcs.append(self._func_decl())
        return Program(functions=funcs)

    def _type(self) -> TypeNode:
        tok = self._cur()
        if tok.kind == TokenKind.KW_INT:
            self._advance()
            return IntType(line=tok.line, col=tok.col)
        if tok.kind == TokenKind.KW_VOID:
            self._advance()
            return VoidType(line=tok.line, col=tok.col)
        raise ParseError(f"expected type, got {tok.kind.name}", tok)

    def _func_decl(self) -> FuncDecl:
        ret_type = self._type()
        name_tok = self._expect(TokenKind.IDENT)
        self._expect(TokenKind.LPAREN)
        params = self._params()
        self._expect(TokenKind.RPAREN)
        body = self._block()
        return FuncDecl(
            return_type=ret_type,
            name=name_tok.value,
            params=params,
            body=body,
            line=name_tok.line,
            col=name_tok.col,
        )

    def _params(self) -> List[Param]:
        params: List[Param] = []
        if self._peek(TokenKind.RPAREN):
            return params
        params.append(self._param())
        while self._peek(TokenKind.COMMA):
            self._advance()
            params.append(self._param())
        return params

    def _param(self) -> Param:
        ptype = self._type()
        name_tok = self._expect(TokenKind.IDENT)
        # Array parameter: int arr[]
        if self._peek(TokenKind.LBRACKET):
            self._advance()
            self._expect(TokenKind.RBRACKET)
            ptype = ArrayType(elem_type=ptype, size=0, line=ptype.line, col=ptype.col)
        return Param(
            param_type=ptype,
            name=name_tok.value,
            line=name_tok.line,
            col=name_tok.col,
        )

    # ----- statements ------------------------------------------------------

    def _block(self) -> List[Stmt]:
        self._expect(TokenKind.LBRACE)
        stmts: List[Stmt] = []
        while not self._peek(TokenKind.RBRACE) and not self._at_end():
            stmts.append(self._stmt())
        self._expect(TokenKind.RBRACE)
        return stmts

    def _stmt(self) -> Stmt:
        tok = self._cur()

        if tok.kind == TokenKind.KW_INT:
            return self._var_or_array_decl()
        if tok.kind == TokenKind.KW_IF:
            return self._if_stmt()
        if tok.kind == TokenKind.KW_WHILE:
            return self._while_stmt()
        if tok.kind == TokenKind.KW_RETURN:
            return self._return_stmt()
        if tok.kind == TokenKind.LBRACE:
            stmts = self._block()
            return Block(stmts=stmts, line=tok.line, col=tok.col)

        return self._expr_stmt()

    def _var_or_array_decl(self) -> Stmt:
        tok = self._cur()
        vtype = self._type()
        name_tok = self._expect(TokenKind.IDENT)

        # Array declaration: int arr[10];
        if self._peek(TokenKind.LBRACKET):
            self._advance()
            size_tok = self._expect(TokenKind.INT_LIT)
            self._expect(TokenKind.RBRACKET)
            self._expect(TokenKind.SEMICOLON)
            return ArrayDecl(
                elem_type=vtype,
                name=name_tok.value,
                size=int(size_tok.value),
                line=tok.line,
                col=tok.col,
            )

        # Variable declaration: int x; or int x = expr;
        init: Optional[Expr] = None
        if self._peek(TokenKind.ASSIGN):
            self._advance()
            init = self._expr()
        self._expect(TokenKind.SEMICOLON)
        return VarDecl(
            var_type=vtype,
            name=name_tok.value,
            init=init,
            line=tok.line,
            col=tok.col,
        )

    def _if_stmt(self) -> IfStmt:
        tok = self._advance()  # consume 'if'
        self._expect(TokenKind.LPAREN)
        cond = self._expr()
        self._expect(TokenKind.RPAREN)
        then_body = self._block()
        else_body: List[Stmt] = []
        if self._peek(TokenKind.KW_ELSE):
            self._advance()
            else_body = self._block()
        return IfStmt(
            condition=cond,
            then_body=then_body,
            else_body=else_body,
            line=tok.line,
            col=tok.col,
        )

    def _while_stmt(self) -> WhileStmt:
        tok = self._advance()  # consume 'while'
        self._expect(TokenKind.LPAREN)
        cond = self._expr()
        self._expect(TokenKind.RPAREN)
        body = self._block()
        return WhileStmt(
            condition=cond, body=body, line=tok.line, col=tok.col
        )

    def _return_stmt(self) -> ReturnStmt:
        tok = self._advance()  # consume 'return'
        value: Optional[Expr] = None
        if not self._peek(TokenKind.SEMICOLON):
            value = self._expr()
        self._expect(TokenKind.SEMICOLON)
        return ReturnStmt(value=value, line=tok.line, col=tok.col)

    def _expr_stmt(self) -> ExprStmt:
        expr = self._expr()
        self._expect(TokenKind.SEMICOLON)
        return ExprStmt(expr=expr, line=expr.line, col=expr.col)

    # ----- expressions (precedence climbing) --------------------------------

    def _expr(self) -> Expr:
        return self._assignment()

    def _assignment(self) -> Expr:
        left = self._or_expr()
        if self._peek(TokenKind.ASSIGN):
            self._advance()
            value = self._assignment()
            if isinstance(left, ArrayAccess):
                return ArrayAssignment(
                    array=left.array,
                    index=left.index,
                    value=value,
                    line=left.line,
                    col=left.col,
                )
            return Assignment(target=left, value=value, line=left.line, col=left.col)
        return left

    def _or_expr(self) -> Expr:
        left = self._and_expr()
        while self._peek(TokenKind.OR):
            op_tok = self._advance()
            right = self._and_expr()
            left = BinOp(
                op="||", left=left, right=right, line=op_tok.line, col=op_tok.col
            )
        return left

    def _and_expr(self) -> Expr:
        left = self._equality()
        while self._peek(TokenKind.AND):
            op_tok = self._advance()
            right = self._equality()
            left = BinOp(
                op="&&", left=left, right=right, line=op_tok.line, col=op_tok.col
            )
        return left

    def _equality(self) -> Expr:
        left = self._comparison()
        while self._cur().kind in (TokenKind.EQ, TokenKind.NEQ):
            op_tok = self._advance()
            right = self._comparison()
            left = BinOp(
                op=op_tok.value,
                left=left,
                right=right,
                line=op_tok.line,
                col=op_tok.col,
            )
        return left

    def _comparison(self) -> Expr:
        left = self._additive()
        while self._cur().kind in (TokenKind.LT, TokenKind.GT, TokenKind.LE, TokenKind.GE):
            op_tok = self._advance()
            right = self._additive()
            left = BinOp(
                op=op_tok.value,
                left=left,
                right=right,
                line=op_tok.line,
                col=op_tok.col,
            )
        return left

    def _additive(self) -> Expr:
        left = self._multiplicative()
        while self._cur().kind in (TokenKind.PLUS, TokenKind.MINUS):
            op_tok = self._advance()
            right = self._multiplicative()
            left = BinOp(
                op=op_tok.value,
                left=left,
                right=right,
                line=op_tok.line,
                col=op_tok.col,
            )
        return left

    def _multiplicative(self) -> Expr:
        left = self._unary()
        while self._cur().kind in (TokenKind.STAR, TokenKind.SLASH, TokenKind.PERCENT):
            op_tok = self._advance()
            right = self._unary()
            left = BinOp(
                op=op_tok.value,
                left=left,
                right=right,
                line=op_tok.line,
                col=op_tok.col,
            )
        return left

    def _unary(self) -> Expr:
        tok = self._cur()
        if tok.kind == TokenKind.MINUS:
            self._advance()
            operand = self._unary()
            return UnaryOp(op="-", operand=operand, line=tok.line, col=tok.col)
        if tok.kind == TokenKind.NOT:
            self._advance()
            operand = self._unary()
            return UnaryOp(op="!", operand=operand, line=tok.line, col=tok.col)
        return self._postfix()

    def _postfix(self) -> Expr:
        expr = self._primary()
        while True:
            if self._peek(TokenKind.LBRACKET):
                self._advance()
                index = self._expr()
                self._expect(TokenKind.RBRACKET)
                expr = ArrayAccess(
                    array=expr, index=index, line=expr.line, col=expr.col
                )
            elif self._peek(TokenKind.LPAREN) and isinstance(expr, VarRef):
                self._advance()
                args = self._args()
                self._expect(TokenKind.RPAREN)
                expr = FuncCall(
                    name=expr.name, args=args, line=expr.line, col=expr.col
                )
            else:
                break
        return expr

    def _args(self) -> List[Expr]:
        args: List[Expr] = []
        if self._peek(TokenKind.RPAREN):
            return args
        args.append(self._expr())
        while self._peek(TokenKind.COMMA):
            self._advance()
            args.append(self._expr())
        return args

    def _primary(self) -> Expr:
        tok = self._cur()

        if tok.kind == TokenKind.INT_LIT:
            self._advance()
            return IntLiteral(value=int(tok.value), line=tok.line, col=tok.col)

        if tok.kind == TokenKind.IDENT:
            self._advance()
            return VarRef(name=tok.value, line=tok.line, col=tok.col)

        if tok.kind == TokenKind.LPAREN:
            self._advance()
            expr = self._expr()
            self._expect(TokenKind.RPAREN)
            return expr

        raise ParseError(f"unexpected token {tok.kind.name}", tok)


def parse(tokens: List[Token]) -> Program:
    return Parser(tokens).parse()
