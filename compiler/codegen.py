"""x86-64 code generator (NASM syntax, System V AMD64 ABI).

Generates assembly that can be assembled with:
    nasm -f elf64 output.asm -o output.o
    gcc -no-pie output.o -o output

Stack layout per function (grows downward):
    [rbp+16+...]  arguments 7+ (if any, passed on stack by caller)
    [rbp+16]      return address (pushed by call)
    [rbp+8]       saved rbp
    [rbp]         ← rbp points here
    [rbp-8]       first local variable / array
    ...

Register parameters (System V): rdi, rsi, rdx, rcx, r8, r9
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
    UnaryOp,
    VarDecl,
    VarRef,
    VoidType,
    WhileStmt,
)

PARAM_REGS = ["rdi", "rsi", "rdx", "rcx", "r8", "r9"]


class CodeGenError(Exception):
    pass


class CodeGenerator:
    def __init__(self) -> None:
        self.output: List[str] = []
        self.label_counter = 0
        self.local_offsets: Dict[str, int] = {}
        self.local_is_array: Dict[str, bool] = {}
        self.stack_size = 0
        self.current_func: Optional[str] = None

    def _emit(self, line: str) -> None:
        self.output.append(line)

    def _label(self, prefix: str = "L") -> str:
        self.label_counter += 1
        return f".{prefix}_{self.label_counter}"

    def generate(self, program: Program) -> str:
        self._emit("section .text")
        self._emit("global main")
        self._emit("")

        # Built-in print_int: prints the integer in rdi followed by newline
        self._emit_print_int()
        self._emit_read_int()

        for func in program.functions:
            self._gen_func(func)

        return "\n".join(self.output) + "\n"

    # ----- built-in runtime ------------------------------------------------

    def _emit_print_int(self) -> None:
        self._emit("print_int:")
        self._emit("    push rbp")
        self._emit("    mov rbp, rsp")
        self._emit("    sub rsp, 48")
        self._emit("    mov rax, rdi")
        self._emit("    lea rsi, [rbp-48]")
        self._emit("    add rsi, 46")
        self._emit("    mov byte [rsi+1], 10")  # newline
        self._emit("    mov rcx, 0")  # digit count
        self._emit("    mov r8, 0")   # negative flag
        self._emit("    cmp rax, 0")
        self._emit("    jge .pi_positive")
        self._emit("    mov r8, 1")
        self._emit("    neg rax")
        self._emit(".pi_positive:")
        self._emit("    cmp rax, 0")
        self._emit("    jne .pi_loop")
        self._emit("    mov byte [rsi], '0'")
        self._emit("    dec rsi")
        self._emit("    inc rcx")
        self._emit("    jmp .pi_done")
        self._emit(".pi_loop:")
        self._emit("    cmp rax, 0")
        self._emit("    je .pi_done")
        self._emit("    xor rdx, rdx")
        self._emit("    mov r9, 10")
        self._emit("    div r9")
        self._emit("    add dl, '0'")
        self._emit("    mov byte [rsi], dl")
        self._emit("    dec rsi")
        self._emit("    inc rcx")
        self._emit("    jmp .pi_loop")
        self._emit(".pi_done:")
        self._emit("    cmp r8, 1")
        self._emit("    jne .pi_write")
        self._emit("    mov byte [rsi], '-'")
        self._emit("    dec rsi")
        self._emit("    inc rcx")
        self._emit(".pi_write:")
        self._emit("    inc rsi")          # rsi = start of string
        self._emit("    add rcx, 1")       # +1 for newline
        self._emit("    mov rax, 1")       # sys_write
        self._emit("    mov rdi, 1")       # stdout
        self._emit("    mov rdx, rcx")     # length
        self._emit("    syscall")
        self._emit("    leave")
        self._emit("    ret")
        self._emit("")

    def _emit_read_int(self) -> None:
        self._emit("read_int:")
        self._emit("    push rbp")
        self._emit("    mov rbp, rsp")
        self._emit("    sub rsp, 32")
        # Read up to 20 bytes from stdin
        self._emit("    mov rax, 0")       # sys_read
        self._emit("    mov rdi, 0")       # stdin
        self._emit("    lea rsi, [rbp-32]")
        self._emit("    mov rdx, 20")
        self._emit("    syscall")
        # Parse integer from buffer
        self._emit("    lea rsi, [rbp-32]")
        self._emit("    xor rax, rax")
        self._emit("    xor rcx, rcx")     # sign flag
        self._emit("    movzx rdx, byte [rsi]")
        self._emit("    cmp dl, '-'")
        self._emit("    jne .ri_parse")
        self._emit("    mov rcx, 1")
        self._emit("    inc rsi")
        self._emit(".ri_parse:")
        self._emit("    movzx rdx, byte [rsi]")
        self._emit("    cmp dl, '0'")
        self._emit("    jb .ri_end")
        self._emit("    cmp dl, '9'")
        self._emit("    ja .ri_end")
        self._emit("    imul rax, 10")
        self._emit("    sub dl, '0'")
        self._emit("    add rax, rdx")
        self._emit("    inc rsi")
        self._emit("    jmp .ri_parse")
        self._emit(".ri_end:")
        self._emit("    cmp rcx, 1")
        self._emit("    jne .ri_done")
        self._emit("    neg rax")
        self._emit(".ri_done:")
        self._emit("    leave")
        self._emit("    ret")
        self._emit("")

    # ----- function generation ---------------------------------------------

    def _gen_func(self, func: FuncDecl) -> None:
        self.current_func = func.name
        self.local_offsets = {}
        self.local_is_array = {}
        self.stack_size = 0

        self._emit(f"{func.name}:")
        self._emit("    push rbp")
        self._emit("    mov rbp, rsp")

        # Reserve space for locals (we'll patch this)
        sub_idx = len(self.output)
        self._emit("    sub rsp, 0")  # placeholder

        # Copy register params to stack slots
        for i, param in enumerate(func.params):
            self._alloc_local(param.name, 8, is_array=isinstance(param.param_type, ArrayType))
            offset = self.local_offsets[param.name]
            if i < len(PARAM_REGS):
                self._emit(f"    mov [rbp-{offset}], {PARAM_REGS[i]}")
            else:
                # Parameters beyond 6 are on the stack above rbp
                stack_offset = 16 + (i - 6) * 8
                self._emit(f"    mov rax, [rbp+{stack_offset}]")
                self._emit(f"    mov [rbp-{offset}], rax")

        # Generate body
        for stmt in func.body:
            self._gen_stmt(stmt)

        # Default return 0 for main, or ret for others
        if func.name == "main":
            self._emit("    xor eax, eax")
        self._emit("    leave")
        self._emit("    ret")
        self._emit("")

        # Patch stack allocation (align to 16)
        aligned = (self.stack_size + 15) & ~15
        self.output[sub_idx] = f"    sub rsp, {aligned}"

    def _alloc_local(self, name: str, size: int, is_array: bool = False) -> int:
        self.stack_size += size
        self.local_offsets[name] = self.stack_size
        self.local_is_array[name] = is_array
        return self.stack_size

    # ----- statements ------------------------------------------------------

    def _gen_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, VarDecl):
            self._alloc_local(stmt.name, 8)
            if stmt.init is not None:
                self._gen_expr(stmt.init)
                offset = self.local_offsets[stmt.name]
                self._emit(f"    mov [rbp-{offset}], rax")

        elif isinstance(stmt, ArrayDecl):
            total_size = stmt.size * 8
            self._alloc_local(stmt.name, total_size, is_array=True)

        elif isinstance(stmt, ExprStmt):
            self._gen_expr(stmt.expr)

        elif isinstance(stmt, ReturnStmt):
            if stmt.value is not None:
                self._gen_expr(stmt.value)
            else:
                self._emit("    xor eax, eax")
            self._emit("    leave")
            self._emit("    ret")

        elif isinstance(stmt, IfStmt):
            self._gen_if(stmt)

        elif isinstance(stmt, WhileStmt):
            self._gen_while(stmt)

        elif isinstance(stmt, Block):
            for s in stmt.stmts:
                self._gen_stmt(s)

    def _gen_if(self, stmt: IfStmt) -> None:
        else_label = self._label("else")
        end_label = self._label("endif")

        self._gen_expr(stmt.condition)
        self._emit("    cmp rax, 0")

        if stmt.else_body:
            self._emit(f"    je {else_label}")
        else:
            self._emit(f"    je {end_label}")

        for s in stmt.then_body:
            self._gen_stmt(s)

        if stmt.else_body:
            self._emit(f"    jmp {end_label}")
            self._emit(f"{else_label}:")
            for s in stmt.else_body:
                self._gen_stmt(s)

        self._emit(f"{end_label}:")

    def _gen_while(self, stmt: WhileStmt) -> None:
        start_label = self._label("while")
        end_label = self._label("wend")

        self._emit(f"{start_label}:")
        self._gen_expr(stmt.condition)
        self._emit("    cmp rax, 0")
        self._emit(f"    je {end_label}")

        for s in stmt.body:
            self._gen_stmt(s)

        self._emit(f"    jmp {start_label}")
        self._emit(f"{end_label}:")

    # ----- expressions -----------------------------------------------------

    def _gen_expr(self, expr: Expr) -> None:
        """Generate code that leaves result in rax."""

        if isinstance(expr, IntLiteral):
            self._emit(f"    mov rax, {expr.value}")

        elif isinstance(expr, VarRef):
            if expr.name not in self.local_offsets:
                raise CodeGenError(f"undeclared variable '{expr.name}'")
            offset = self.local_offsets[expr.name]
            if self.local_is_array.get(expr.name, False):
                self._emit(f"    lea rax, [rbp-{offset}]")
            else:
                self._emit(f"    mov rax, [rbp-{offset}]")

        elif isinstance(expr, Assignment):
            self._gen_expr(expr.value)
            if isinstance(expr.target, VarRef):
                offset = self.local_offsets[expr.target.name]
                self._emit(f"    mov [rbp-{offset}], rax")

        elif isinstance(expr, ArrayAssignment):
            # Evaluate value first, push it
            self._gen_expr(expr.value)
            self._emit("    push rax")
            # Evaluate array base address
            self._gen_expr(expr.array)
            self._emit("    push rax")
            # Evaluate index
            self._gen_expr(expr.index)
            self._emit("    pop rcx")      # base address
            self._emit("    imul rax, 8")
            self._emit("    add rcx, rax")
            self._emit("    pop rax")      # value
            self._emit("    mov [rcx], rax")

        elif isinstance(expr, ArrayAccess):
            # Evaluate base address
            self._gen_expr(expr.array)
            self._emit("    push rax")
            # Evaluate index
            self._gen_expr(expr.index)
            self._emit("    pop rcx")
            self._emit("    imul rax, 8")
            self._emit("    add rcx, rax")
            self._emit("    mov rax, [rcx]")

        elif isinstance(expr, BinOp):
            self._gen_binop(expr)

        elif isinstance(expr, UnaryOp):
            self._gen_expr(expr.operand)
            if expr.op == "-":
                self._emit("    neg rax")
            elif expr.op == "!":
                self._emit("    cmp rax, 0")
                self._emit("    sete al")
                self._emit("    movzx rax, al")

        elif isinstance(expr, FuncCall):
            self._gen_call(expr)

        else:
            raise CodeGenError(f"unsupported expression: {type(expr).__name__}")

    def _gen_binop(self, expr: BinOp) -> None:
        # Short-circuit for && and ||
        if expr.op == "&&":
            end_label = self._label("and_end")
            self._gen_expr(expr.left)
            self._emit("    cmp rax, 0")
            self._emit(f"    je {end_label}")
            self._gen_expr(expr.right)
            self._emit("    cmp rax, 0")
            self._emit("    setne al")
            self._emit("    movzx rax, al")
            self._emit(f"{end_label}:")
            return

        if expr.op == "||":
            end_label = self._label("or_end")
            self._gen_expr(expr.left)
            self._emit("    cmp rax, 0")
            self._emit(f"    jne {end_label}")
            self._gen_expr(expr.right)
            self._emit(f"{end_label}:")
            self._emit("    cmp rax, 0")
            self._emit("    setne al")
            self._emit("    movzx rax, al")
            return

        # Evaluate left, push, evaluate right, pop left into rcx
        self._gen_expr(expr.left)
        self._emit("    push rax")
        self._gen_expr(expr.right)
        self._emit("    mov rcx, rax")   # right in rcx
        self._emit("    pop rax")         # left in rax

        if expr.op == "+":
            self._emit("    add rax, rcx")
        elif expr.op == "-":
            self._emit("    sub rax, rcx")
        elif expr.op == "*":
            self._emit("    imul rax, rcx")
        elif expr.op == "/":
            self._emit("    cqo")
            self._emit("    idiv rcx")
        elif expr.op == "%":
            self._emit("    cqo")
            self._emit("    idiv rcx")
            self._emit("    mov rax, rdx")
        elif expr.op in ("==", "!=", "<", ">", "<=", ">="):
            self._emit("    cmp rax, rcx")
            set_instr = {
                "==": "sete",
                "!=": "setne",
                "<": "setl",
                ">": "setg",
                "<=": "setle",
                ">=": "setge",
            }[expr.op]
            self._emit(f"    {set_instr} al")
            self._emit("    movzx rax, al")

    def _gen_call(self, expr: FuncCall) -> None:
        # Push args that go on stack (>6) in reverse order
        stack_args = len(expr.args) - len(PARAM_REGS)
        if stack_args > 0:
            for i in range(len(expr.args) - 1, 5, -1):
                self._gen_expr(expr.args[i])
                self._emit("    push rax")

        # Evaluate register args, save to stack temporarily
        reg_count = min(len(expr.args), len(PARAM_REGS))
        for i in range(reg_count):
            self._gen_expr(expr.args[i])
            self._emit("    push rax")

        # Pop into the correct registers (reverse order)
        for i in range(reg_count - 1, -1, -1):
            self._emit(f"    pop {PARAM_REGS[i]}")

        # Align stack to 16 bytes before call
        # The push/pops above may have misaligned the stack
        self._emit("    xor eax, eax")  # AL=0 for varargs
        self._emit(f"    call {expr.name}")

        # Clean up stack args
        if stack_args > 0:
            self._emit(f"    add rsp, {stack_args * 8}")


def generate(program: Program) -> str:
    return CodeGenerator().generate(program)
