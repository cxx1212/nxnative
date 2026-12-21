# AArch64 instruction encoders of the NSO rewriter (dm/tools/patch_nso.py) and of the per-build patch files (dm/tools/sdk_patches.py, dm/games/<id>/patches.py),
# which assemble their stubs with them. Each returns the instruction word; a branch asserts its reach
def B(frm, to):
    off = to - frm; assert -(1 << 27) <= off < (1 << 27) and off % 4 == 0
    return 0x14000000 | ((off >> 2) & 0x3FFFFFF)
def BL(frm, to): return B(frm, to) | 0x80000000
def CBNZW(t, frm, to):   # cbnz wt, to
    off = to - frm; assert -(1 << 20) <= off < (1 << 20) and off % 4 == 0
    return 0x35000000 | (((off >> 2) & 0x7FFFF) << 5) | t
def STP(t, t2, n, off): return 0xA9000000 | (((off // 8) & 0x7F) << 15) | (t2 << 10) | (n << 5) | t
def LDP(t, t2, n, off): return 0xA9400000 | (((off // 8) & 0x7F) << 15) | (t2 << 10) | (n << 5) | t
def STP_PRE(t, t2, n, off): return 0xA9800000 | (((off // 8) & 0x7F) << 15) | (t2 << 10) | (n << 5) | t
def LDP_POST(t, t2, n, off): return 0xA8C00000 | (((off // 8) & 0x7F) << 15) | (t2 << 10) | (n << 5) | t
def STUR(t, n, off): return 0xF8000000 | ((off & 0x1FF) << 12) | (n << 5) | t   # stur xt,[xn,#off] (off may be negative)
def LDUR(t, n, off): return 0xF8400000 | ((off & 0x1FF) << 12) | (n << 5) | t   # ldur xt,[xn,#off]
def LDRX(t, n, imm12=0): return 0xF9400000 | (imm12 << 10) | (n << 5) | t
def STRX(t, n, imm12=0): return 0xF9000000 | (imm12 << 10) | (n << 5) | t
def MOVX(dd, m): return 0xAA0003E0 | (m << 16) | dd   # mov xd, xm (orr xd, xzr, xm)
def MRS_TPIDRRO(t): return 0xD53BD060 | t
def ADRP(dd, pc, target):
    imm = ((target & ~0xFFF) - (pc & ~0xFFF)) >> 12; assert -(1 << 20) <= imm < (1 << 20)
    return 0x90000000 | ((imm & 3) << 29) | (((imm >> 2) & 0x7FFFF) << 5) | dd
def ADDI(dd, n, imm12, sh=0): return 0x91000000 | (sh << 22) | (imm12 << 10) | (n << 5) | dd
def ADDR(dd, n, m): return 0x8B000000 | (m << 16) | (n << 5) | dd
def SUBI(dd, n, imm12, sh=0): return 0xD1000000 | (sh << 22) | (imm12 << 10) | (n << 5) | dd
def BR(n): return 0xD61F0000 | (n << 5)
def CMPR(n, m): return 0xEB00001F | (m << 16) | (n << 5)   # cmp xn, xm (subs xzr)
def BEQ(frm, to):
    off = to - frm; assert -(1 << 20) <= off < (1 << 20) and off % 4 == 0
    return 0x54000000 | (((off >> 2) & 0x7FFFF) << 5)
def BRK(imm): return 0xD4200000 | ((imm & 0xFFFF) << 5)
def BLR(n): return 0xD63F0000 | (n << 5)
NOP = 0xD503201F

# Encoders and the stub assembler of the wider-screen patches (Super Mario Bros. Wonder)
def LDRW(t, n, off): return 0xB9400000 | ((off // 4) << 10) | (n << 5) | t          # ldr wt,[xn,#off]
def LDRS(t, n, off): return 0xBD400000 | ((off // 4) << 10) | (n << 5) | t          # ldr st,[xn,#off]
def CBZW(t, frm, to): return 0x34000000 | ((((to - frm) // 4) & 0x7FFFF) << 5) | t  # cbz wt,to
def CBZX(t, frm, to): return 0xB4000000 | ((((to - frm) // 4) & 0x7FFFF) << 5) | t  # cbz xt,to
def BCOND(cond, frm, to): return 0x54000000 | ((((to - frm) // 4) & 0x7FFFF) << 5) | cond   # b.cond to (eq 0, ne 1, hi 8, ls 9, ge 10, lt 11, gt 12, le 13)
def FCMP0(s): return 0x1E202008 | (s << 5)                                          # fcmp ss,#0.0
def FCMPR(a, b): return 0x1E202000 | (b << 16) | (a << 5)                           # fcmp sa,sb
def FMUL(d, a, b): return 0x1E200800 | (b << 16) | (a << 5) | d                     # fmul sd,sa,sb
def FSUB(d, a, b): return 0x1E203800 | (b << 16) | (a << 5) | d                     # fsub sd,sa,sb
def FABS(d, a): return 0x1E20C000 | (a << 5) | d                                    # fabs sd,sa
def FMAX(d, a, b): return 0x1E204800 | (b << 16) | (a << 5) | d                     # fmax sd,sa,sb
def STRS_PRE(t, off): return 0xBC000000 | ((off & 0x1FF) << 12) | (3 << 10) | (31 << 5) | t   # str st,[sp,#off]!
def LDRS_POST(t, off): return 0xBC400000 | ((off & 0x1FF) << 12) | (1 << 10) | (31 << 5) | t  # ldr st,[sp],#off
def MOVW(d, m): return 0x2A0003E0 | (m << 16) | d                                   # mov wd,wm
def MOVZW(d, imm16, hw=0): return 0x52800000 | (hw << 21) | (imm16 << 5) | d        # movz wd,#imm16,hw
def MOVKW(d, imm16, hw=0): return 0x72800000 | (hw << 21) | (imm16 << 5) | d        # movk wd,#imm16,hw
def FMOVW(s, w): return 0x1E270000 | (w << 5) | s                                   # fmov ss,ww
def FMOV1(d): return 0x1E2E1000 | d                                                  # fmov sd,#1.0
def SCVTF(d, w): return 0x1E220000 | (w << 5) | d                                   # scvtf sd,ww
def FCVTZS(w, s): return 0x1E380000 | (s << 5) | w                                  # fcvtzs ww,ss
def CMPW(n, imm): return 0x7100001F | (imm << 10) | (n << 5)                        # cmp wn,#imm
def CSELW(d, n, m, cond): return 0x1A800000 | (m << 16) | (cond << 12) | (n << 5) | d   # csel wd,wn,wm,cond
def ADDW(d, n, m): return 0x0B000000 | (m << 16) | (n << 5) | d                     # add wd,wn,wm
def FDIV(d, a, b): return 0x1E201800 | (b << 16) | (a << 5) | d                     # fdiv sd,sa,sb

class Stub:
    # A stub assembled from words and labels: items are ('w', word), ('adrp', rd, target), ('b'/'cbz'/'bcond', ..., label)
    def __init__(self, ctx):
        self.ctx = ctx; self.items = []; self.labels = {}
    def w(self, word): self.items.append(('w', word))
    def adrp(self, rd, target): self.items.append(('adrp', rd, target))
    def label(self, name): self.labels[name] = len(self.items)
    def b(self, name): self.items.append(('b', name))
    def bl(self, addr): self.items.append(('bl', addr))   # bl to an absolute address in the module (a game function the stub calls)
    def cbz(self, t, name): self.items.append(('cbz', t, name))
    def cbzx(self, t, name): self.items.append(('cbzx', t, name))
    def bcond(self, cond, name): self.items.append(('bcond', cond, name))
    def emit_all(self):
        start = self.ctx.here()
        for i, it in enumerate(self.items):
            at = start + 4 * i
            if it[0] == 'w': self.ctx.emit(it[1])
            elif it[0] == 'adrp': self.ctx.emit(ADRP(it[1], at, it[2]))
            elif it[0] == 'b': self.ctx.emit(B(at, start + 4 * self.labels[it[1]]))
            elif it[0] == 'bl': self.ctx.emit(BL(at, it[1]))
            elif it[0] == 'cbz': self.ctx.emit(CBZW(it[1], at, start + 4 * self.labels[it[2]]))
            elif it[0] == 'cbzx': self.ctx.emit(CBZX(it[1], at, start + 4 * self.labels[it[2]]))
            elif it[0] == 'bcond': self.ctx.emit(BCOND(it[1], at, start + 4 * self.labels[it[2]]))
        return start
