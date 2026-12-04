"""Minimal MIPS (Allegrex subset) assembler for the code patches: asm(text, org) -> bytes.

One instruction per line, `label:` lines, `;` comments, numbers in any Python base. Branch targets are labels or
absolute code offsets (`b 0x4c068`). Only the ops the patches use; check new ops with capstone (.venv).
"""
import re
import struct

REGS = {n: i for i, n in enumerate('zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 '
                                   's0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split())}
R3 = {'addu': 0x21, 'subu': 0x23, 'and': 0x24, 'or': 0x25, 'nor': 0x27, 'slt': 0x2a, 'sltu': 0x2b,
      'movn': 0x0b}                                   # rd, rs, rt
SHV = {'sllv': 4, 'srlv': 6}                          # rd, rt, rs
SH = {'sll': 0, 'srl': 2, 'sra': 3}                   # rd, rt, sa
IMM = {'addiu': 9, 'andi': 12, 'ori': 13, 'slti': 10}  # rt, rs, imm
MEM = {'lb': 32, 'lh': 33, 'lw': 35, 'lbu': 36, 'lhu': 37, 'sb': 40, 'sh': 41, 'sw': 43}


def _r(s):
    return REGS[s.strip().lstrip('$')]


def asm(text, org):
    lines, labels, pc = [], {}, org
    for raw in text.splitlines():
        s = raw.split(';')[0].strip()
        if not s:
            continue
        if s.endswith(':'):
            labels[s[:-1]] = pc
            continue
        lines.append((pc, s))
        pc += 4
    out = bytearray()
    for pc, s in lines:
        op, _, rest = s.partition(' ')
        a = [x.strip() for x in rest.split(',')] if rest else []

        def tgt(x):
            off = labels[x] if x in labels else int(x, 0)
            d = (off - pc - 4) >> 2
            assert -0x8000 <= d < 0x8000, s
            return d & 0xffff

        if op == 'nop':
            w = 0
        elif op == 'move':
            w = (_r(a[1]) << 21) | (_r(a[0]) << 11) | 0x21
        elif op in R3:
            w = (_r(a[1]) << 21) | (_r(a[2]) << 16) | (_r(a[0]) << 11) | R3[op]
        elif op in SHV:
            w = (_r(a[2]) << 21) | (_r(a[1]) << 16) | (_r(a[0]) << 11) | SHV[op]
        elif op in SH:
            w = (_r(a[1]) << 16) | (_r(a[0]) << 11) | ((int(a[2], 0) & 31) << 6) | SH[op]
        elif op == 'mult':
            w = (_r(a[0]) << 21) | (_r(a[1]) << 16) | 0x18
        elif op == 'mflo':
            w = (_r(a[0]) << 11) | 0x12
        elif op == 'jr':
            w = (_r(a[0]) << 21) | 8
        elif op in IMM:
            w = (IMM[op] << 26) | (_r(a[1]) << 21) | (_r(a[0]) << 16) | (int(a[2], 0) & 0xffff)
        elif op in MEM:
            m = re.fullmatch(r'(-?\w*)\((\$?\w+)\)', a[1])
            w = (MEM[op] << 26) | (_r(m[2]) << 21) | (_r(a[0]) << 16) | (int(m[1] or '0', 0) & 0xffff)
        elif op in ('beqz', 'bnez'):
            w = ((4 if op == 'beqz' else 5) << 26) | (_r(a[0]) << 21) | tgt(a[1])
        elif op in ('beq', 'bne'):
            w = ((4 if op == 'beq' else 5) << 26) | (_r(a[0]) << 21) | (_r(a[1]) << 16) | tgt(a[2])
        elif op in ('blez', 'bgtz'):
            w = ((6 if op == 'blez' else 7) << 26) | (_r(a[0]) << 21) | tgt(a[1])
        elif op == 'bal':  # bgezal zero: PC-relative call, needs no relocation
            w = (1 << 26) | (0x11 << 16) | tgt(a[0])
        elif op == 'b':
            w = (4 << 26) | tgt(a[0])
        elif op == 'lui':
            w = (15 << 26) | (_r(a[0]) << 16) | (int(a[1], 0) & 0xffff)
        elif op == 'sltiu':
            w = (11 << 26) | (_r(a[1]) << 21) | (_r(a[0]) << 16) | (int(a[2], 0) & 0xffff)
        elif op == 'jalr':
            w = (_r(a[0]) << 21) | (31 << 11) | 9
        elif op == '.word':
            w = int(a[0], 0)
        else:
            raise ValueError('mips.asm: unknown op %r' % s)
        out += struct.pack('<I', w)
    return bytes(out)
