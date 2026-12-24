# One Piece: Pirate Warriors 4 (010089C00DA6A000): the rewriter's patches of this game's own builds. dm/tools/patch_nso.py loads every profile's patches.py and applies those of a module's NSO build ID;
# CUTS, OBS and FRAME_STEP as described there ("Registered patches"). Patches of Nintendo SDK module builds are in dm/tools/sdk_patches.py
import struct
from nso_asm import ADRP, B, Stub, LDRW, LDRS, LDRX, STRX, CBZW, MOVZW, MOVX, MOVW, CMPW, ADDI, STP_PRE, LDP_POST, FCMP0, FCMPR, FMUL, FMOV1

# 1.8.7 (v1179648): the launcher's fourteen cheats as build-time stubs. The cheats are the published Atmosphere cheat file
# for this build (build ID D50E5061674139A1, which is this main's build ID): code-cave bodies called from hooks in main,
# plus four single-instruction writes. The iPhone's signed code pages refuse the cheat VM's run-time text writes
# (hle_cheats.c turns such a cheat off there), so each cheat is a stub: while its switch is on it runs the cave body,
# while off the game's own instruction (state +0x120 + 4*(slot-1), written by the host from DM_CHEAT_SLOT1..14,
# loader.c; settings.tsv rows default off). The slots moved off +0xc0 in the 2026-12-22 fix build: +0xe0..+0x10f
# is the wider screen's slot block (loader.c's screen-shape constants, hle_nvn.c's wide rescue zeroing), which
# overlapped slots 9-16 there. Each stub also counts its firings in the state page (applied +0x160, fallback
# +0x1a0, bad-link +0x1e0, each +4*(slot-1)) so a device log proves the switches reach the stubs (hle_nvn.c). The cave bodies are transplanted word for word, their internal branches
# keeping their offsets; a body's ret becomes a branch back to the hook's next instruction, except the partner-points
# body, whose ret is the cheat (it returns 9999 from a leaf getter, so the stub restores x16 and returns). The wrapper
# saves and restores x16 and touches no flags, so a site keeps its registers either way; x16/w17 are also free at
# every site (checked by disassembly). fs_site asserts each site's original bytes at patch time, so a build whose
# bytes differ gets no cheat stub at all (the patch aborts rather than writing over unknown code). The cheat VM leaves
# a stubbed cheat to its stub (hle_cheats.c, the OPW4_CHEATS fixup).
# Two source defects are repaired, not reproduced: the all-coins cave writes its five words to one address (only its
# final branch back ever runs, a no-op); read in order they are mov w14,#777 / strh w14,[x12,x9,lsl #1] / the hook's
# own ldrh w12,[x12,x9,lsl #1] / branch back, which is the stub below (the fifth word is dead). The one-hit-break
# cave clobbers x20, which its hook's function still uses (main+0x375f0 loads through it); the stub saves and
# restores x20 around that body. After the cheats, the frame step selects the game's own 60 Hz timing mode the way
# Persona 5 Strikers does, gated on the launcher's frame-rate target so 30 stays one switch away (README.md).
def frame_step(ctx):
    here, emit, fs_site, fs_put, STATE = ctx.here, ctx.emit, ctx.site, ctx.put, ctx.state
    PUSH16, POP16, RET = 0xF81F0FF0, 0xF84107F0, 0xD65F03C0   # str x16,[sp,#-16]! / ldr x16,[sp],#16 / ret
    PUSH20, POP20 = 0xF81F0FF4, 0xF84107F4                     # str x20,[sp,#-16]! / ldr x20,[sp],#16
    def orig_word(site, orig):
        fs_site(site, orig); return struct.unpack('<I', bytes.fromhex(orig))[0]
    SLOT0, CTR_APPLIED, CTR_FALLBACK, CTR_BADLINK, CTR_GUARD = 0x120, 0x160, 0x1A0, 0x1E0, 0x240   # state-page cheat slots and firing counters (loader.c writes the slots, zeroes the counters)
    def count(st, base_off, slot):   # x16 = the state page (the wrapper's adrp, or side()'s own): bump one firing counter; add sets no flags, so a side test's cmp survives
        st.w(LDRW(17, 16, base_off + 4 * (slot - 1))); st.w(0x11000400 | (17 << 5) | 17); st.w(0xB9000000 | (((base_off + 4 * (slot - 1)) // 4) << 10) | (16 << 5) | 17)   # ldr w17,[x16,#ctr]; add w17,w17,#1; str w17,[x16,#ctr]
    def cheat(slot, site, orig, body, why, ret=False, save_x20=False):
        ow = orig_word(site, orig)
        st = Stub(ctx)
        st.w(PUSH16); st.adrp(16, STATE); st.w(LDRW(17, 16, SLOT0 + 4 * (slot - 1))); st.cbz(17, 'orig'); count(st, CTR_APPLIED, slot); st.w(POP16)
        if save_x20: st.w(PUSH20)
        if callable(body): body(st)
        else:
            for w in body: st.w(w)
        if save_x20: st.w(POP20)
        if ret:
            st.w(RET); st.label('orig'); st.w(POP16); st.w(ow)
        else:
            st.b('back'); st.label('orig'); st.w(POP16); st.w(ow); st.label('back')
        st.items.append(('b', 'out')); st.label('out')
        start = st.emit_all(); emit(B(here(), site + 4))
        fs_put(site, [B(site, start)], why)
    # The side flag the battle cheats read: [x21+8] -> +0x2b0 -> +0x118 -> +0xf0 -> byte +0x232 (0 = the player's side).
    # Every link is pointer-checked: the chain's sub-objects are absent for some battle entities (the published cave walks
    # it unchecked and the game faults at the +0xf0 load when a link is null or a small non-pointer, seen on device
    # 2026-12-21 with switches 1/2/5/6 on). The 2026-12-22 fix build adds the game's own validity test and a fallback,
    # after the merged build's cheats had no effect in crowd battles: the game itself reads the side only when the
    # second link's kind byte (+6) is at most 1 (main+0x1955c: ldrb [B+6]; cmp #1; b.hi skip; ldr [B+0xf0]...), so a
    # crowd entity whose B is another kind carries no side object at +0xf0 and the old guard's garbage byte (or a
    # small non-pointer link) sent the stub down the no-cheat path. The primary chain now checks that kind byte, and
    # slots 1/2 fall back to the chain the game's damage code itself uses (main+0x1dc60: [[x21+0x10]+0x118] -> +0xf0
    # -> +0x232, null-checked), which reaches the side for hit contexts the primary chain misses. Slots 5/6 (the shield
    # and dizziness hooks, x19 context) mirror that fallback on [x19+0x10] with the kind test added: their primary chain
    # read bad-link on every trigger on device (2026-12-22/23) and no read in either hook function confirms what +0x10
    # holds there, so a mirrored link of the wrong kind walks no further and the counters say which path ran. A link that is
    # still bad runs the body's own no-cheat path. Each outcome bumps its state-page counter (applied / fallback /
    # bad-link), so the next device log shows which path each cheat took. The side test itself (ldrb + cmp) is the
    # cave's, unchanged.
    def side(st, null_label, reg=0, base=21, words=(0xF94006A0, 0xF9415800, 0xF9408C00, 0xF9407800, 0x3948C800, 0x7100001F), slot=0, fallback=False, fb_kind=False):
        fb = 'fb' if fallback else ('bad' if slot else null_label)
        def guard(r, to):   # a link that is no guest pointer: 0 or a small non-pointer (0xff00 seen on device), or at/above 2^39, a Switch address's ceiling -- a float bit pattern in the field (0x3f8000000000ff00 seen on device 2026-12-23, the v7 crash in this stub's own primary chain: the kind byte passed and the +0x118 field held float data, which a lower bound alone let through to the +0xf0 load). A range refusal counts in the guard column (CTR_GUARD) through a trampoline, apart from a kind refusal, which goes straight to fb/bad
            tgt = {'fb': 'guard_fb', 'bad': 'guard_bad'}.get(to, to) if slot else to
            st.w(0xF1000000 | (1 << 22) | (0x100 << 10) | (r << 5) | 31)   # cmp x{r}, #0x100000
            st.bcond(3, tgt)                                                 # b.lo: not a pointer
            st.w(0xF2596000 | (r << 5) | 31)                                 # tst x{r}, #~((1<<39)-1)
            st.bcond(1, tgt)                                                 # b.ne: a bit at/above 39, not a guest pointer
        def ldrx(rd, rn, off): return 0xF9400000 | ((off // 8) << 10) | (rn << 5) | rd
        def ldrb(rd, rn, off): return 0x39400000 | (off << 10) | (rn << 5) | rd
        guard(base, fb)
        st.w(words[0]); guard(reg, fb)
        st.w(words[1]); guard(reg, fb)
        st.w(ldrb(17, reg, 6)); st.w(CMPW(17, 1)); st.bcond(8, fb)   # ldrb w17,[B+6]; cmp w17,#1; b.hi: not a side-carrying kind (the game's own test, main+0x1955c)
        st.w(words[2]); guard(reg, fb)
        st.w(words[3]); guard(reg, fb)
        st.w(words[4])
        # no counter here: the wrapper's applied bump counts every slot-on execution, so primary-chain
        # resolutions read as applied - fallback - bad-link in the log
        st.w(words[5])   # cmp w{reg},#0
        if fallback:
            st.b('side_ok')
            st.label('guard_fb'); st.adrp(16, STATE); count(st, CTR_GUARD, slot); st.b('fb')
            st.label('fb')
            st.w(ldrx(reg, base, 0x10)); guard(reg, 'bad')          # [x21+0x10]: the damage code's own context object (main+0x38400); slots 5/6 mirror it on their x19 context, whose +0x10 no read in either hook function confirms, so their fallback also takes the kind test below
            if fb_kind: st.w(ldrb(17, reg, 6)); st.w(CMPW(17, 1)); st.bcond(8, 'bad')   # not a side-carrying kind: the mirrored link is not the damage context, walk no further
            st.w(ldrx(reg, reg, 0x118)); guard(reg, 'bad')
            st.w(ldrx(reg, reg, 0xF0)); guard(reg, 'bad')
            st.w(ldrb(reg, reg, 0x232))
            if slot: st.adrp(16, STATE); count(st, CTR_FALLBACK, slot)
            st.w(0x7100001F | (reg << 5))                            # cmp w{reg},#0
            st.b('side_ok')
            st.label('guard_bad'); st.adrp(16, STATE); count(st, CTR_GUARD, slot); st.b('bad')
            st.label('bad')
            if slot: st.adrp(16, STATE); count(st, CTR_BADLINK, slot)
            st.b(null_label)
            st.label('side_ok')
        elif slot:
            st.b('side_ok')
            st.label('guard_bad'); st.adrp(16, STATE); count(st, CTR_GUARD, slot); st.b('bad')
            st.label('bad')
            st.adrp(16, STATE); count(st, CTR_BADLINK, slot)
            st.b(null_label)
            st.label('side_ok')
    def body1(st):   # one-hit kill: on the enemy side the damage value becomes the target's HP field
        side(st, 'done', slot=1, fallback=True); st.bcond(0, 'done')   # player side: no cheat
        st.w(0xF94012A0)                       # ldr x0,[x21,#0x20]
        st.w(0xF1000000 | (1 << 22) | (0x100 << 10) | 31); st.bcond(3, 'done')   # the same range guard as the side chain: no guest pointer, no cheat (the game dereferences it itself right after, so a bad field stays the game's crash, not the stub's)
        st.w(0xF2596000 | 31); st.bcond(1, 'done')
        st.w(0xB9402401)                       # ldr w1,[x0,#0x24]
        st.label('done'); st.w(0xF94012A0)     # the hook's own ldr x0,[x21,#0x20]
    cheat(1, 0x38534, 'a01240f9', body1,
          'cheat (launcher switch 1): one-hit kill: the damage value becomes the target\'s HP field ([x21+0x20]+0x24) on the enemy side; a null side-chain link runs the hook\'s own load')
    def body2(st):   # HP does not decrease: zero the damage float on the player's side
        side(st, 'done', slot=2, fallback=True); st.bcond(1, 'done')   # enemy side: no cheat
        st.w(0x1E2703EB)                       # fmov s11, wzr
        st.label('done'); st.w(0x1E380161)     # fcvtzs w1, s11 (the hook's own instruction)
    cheat(2, 0x38530, '6101381e', body2,
          'cheat (launcher switch 2): HP does not decrease: the damage float is zeroed on the player\'s side before fcvtzs; a null side-chain link runs fcvtzs unzeroed')
    cheat(3, 0x198E8, '004940bd', [0xBD404900, 0xBD004500],
          'cheat (launcher switch 3): stamina stays full: the getter also writes the max ([x8+0x48]) back to the current value ([x8+0x44])')
    cheat(4, 0x3E2B4, '2018201e', [0xBD401901, 0xBD001D01, 0x1E201820],
          'cheat (launcher switch 4): special gauge full: the gauge ratio getter writes the max ([x8+0x18]) to the current value ([x8+0x1c]) first')
    def body5(st):   # one-hit break: on the enemy side the shield damage becomes the shield max (fallback as slots 1/2, kind-checked: every trigger read bad-link on device while the primary chain alone carried it, 2026-12-22/23)
        side(st, 'done', reg=20, base=19, words=(0xF9400674, 0xF9415A94, 0xF9408E94, 0xF9407A94, 0x3948CA94, 0x7100029F), slot=5, fallback=True, fb_kind=True)
        st.bcond(0, 'done')                    # player side: no cheat
        st.w(0x1E204008)                       # fmov s8, s0
        st.label('done'); st.w(0x1E283821)     # fsub s1, s1, s8 (the hook's own instruction)
    cheat(5, 0x375A4, '2138281e', body5,
          'cheat (launcher switch 5): one-hit break: on the enemy side the shield damage becomes the shield max (s8 = s0) before fsub; a null side-chain link runs fsub unchanged', save_x20=True)
    def body6(st):   # enemy dizziness does not recover: the decay fsub runs only on the player's side (its cave reads the side through x19; fallback as slot 5)
        side(st, 'run', base=19, words=(0xF9400660, 0xF9415800, 0xF9408C00, 0xF9407800, 0x3948C800, 0x7100001F), slot=6, fallback=True, fb_kind=True); st.bcond(1, 'done')   # enemy side: skip the decay
        st.label('run'); st.w(0x1E213800)      # fsub s0, s0, s1 (the hook's own instruction; also the null-link path)
        st.label('done')
    cheat(6, 0x3A314, '0038211e', body6,
          'cheat (launcher switch 6): enemy dizziness does not recover: the decay fsub runs only on the player\'s side; a null side-chain link runs the decay as the game does')
    cheat(7, 0x2246FC, '08d94879', [0x52A4E1E0, 0x7284E1E0, 0xB9046D00, 0xB9047100, 0x7948D900],
          'cheat (launcher switch 7): partner points max: both point fields ([x8+0x46c], [x8+0x470]) become 0x270f270f and the getter returns 9999', ret=True)
    cheat(8, 0x224248, '8c796978', [0x5280612E, 0x7829798E, 0x7869798C],
          'cheat (launcher switch 8): all coins after a fight: each coin entry becomes 777 before the totals loop reads it (source cave repaired, see above)')
    cheat(9, 0x1DCA4, '09050011', [0x32120BE9],
          'cheat (launcher switch 9): combo count max: the increment becomes 0x1c000, clamped to 99999 by the code after it')
    cheat(10, 0x1C480, '800240bd', [0x1E2703E0],
          'cheat (launcher switch 10): combo without interruption: the combo timer\'s decrement loads as 0')
    cheat(11, 0x1B1018, '4925899a', [0x2A0A03E9],
          'cheat (launcher switch 11): kills max: the clamp csinc becomes mov w9,w10 (99999)')
    cheat(12, 0x1A5E90, 'f303012a', [0x52800013],
          'cheat (launcher switch 12): money does not decrease: the cost argument becomes 0')
    cheat(13, 0x1B0EC0, '081140b9', [0xA93E1FE6, 0x52A81C06, 0xB9401107, 0x6B0600FF, 0x5400004B, 0xB900111F, 0xB9401108, 0xA97E1FE6],
          'cheat (launcher switch 13): task time under 7 s: an elapsed time of 7.0 s or more ([x8+0x10]) is zeroed before it is read')
    cheat(14, 0x39DFE4, '011040bd', [0xA93E1FE6, 0x52A87A46, 0xB9401007, 0x6B0600FF, 0x5400006A, 0x52A882C6, 0xB9001006, 0xBD401001, 0xA97E1FE6],
          'cheat (launcher switch 14): infinite countdown: a remaining time under 420 s ([x0+0x10]) is raised to 600 s before it is read')

    # The enemy density choice (the launcher's DM_ENEMY_DENSITY, state +0x220: 100 original, 70, 50, 35; loader.c writes it, the counters at
    # +0x224..+0x234 are logged by hle_nvn.c): the single-member spawn at main+0x910e0 counts a group's active entities and refuses past
    # byte[group+0x1a] (leader + members, typically 8) with the game's own failure return, which both spawn loops already handle. This stub
    # hooks that comparison (0x91150, cmp w21, w22: w21 active, w22 the cap, x19 the group, w20 the member slot) and shrinks w22 only for an
    # enemy member (35 takes ceil(cap * 35 / 100), 8 -> 3: leader + 2 members): slot 0 is the leader and always passes (the named allocator main+0x99390 serves only slot 0; every slot above 0 takes
    # the soldier allocator main+0x9e300, pool class >= 4, and scripted named spawns never pass here), a player-side group
    # (byte[group+0xc] == 0, copied from the def's side byte) always passes, and any mode but 70/50 is the original comparison. 70 takes
    # ceil(cap * 7 / 10) (8 -> 6: leader + 5 members), 50 takes ceil(cap / 2) (8 -> 4). The group's member target is untouched, so kills
    # still refill to the scaled cap and the total is unchanged; only the concurrent density drops. x16/x17 are saved and restored, the
    # flags are rebuilt by the original comparison at the end, and w22 is overwritten by the slot-pointer arithmetic right after it
    ow = orig_word(0x91150, 'bf02166b')
    st = Stub(ctx)
    def dcount(off):   # x16 = the state page: bump one density counter (the cheat counters' form)
        st.adrp(16, STATE); st.w(LDRW(17, 16, off)); st.w(0x11000400 | (17 << 5) | 17); st.w(0xB9000000 | ((off // 4) << 10) | (16 << 5) | 17)
    st.w(STP_PRE(16, 17, 31, -16))
    st.cbz(20, 'leader')                                            # slot 0: the leader, never scaled
    st.w(0x39400000 | (12 << 10) | (19 << 5) | 17); st.cbz(17, 'ally')   # ldrb w17, [x19, #0xc]: the group's side; 0 = the player's side
    st.adrp(16, STATE); st.w(LDRW(17, 16, 0x220))                   # the density mode
    st.w(CMPW(17, 70)); st.bcond(0, 's70'); st.w(CMPW(17, 35)); st.bcond(0, 's35'); st.w(CMPW(17, 50)); st.bcond(1, 'noop')
    st.w(0x11000400 | (1 << 10) | (22 << 5) | 17)                   # 50: add w17, w22, #1
    st.w(0x53000000 | (1 << 16) | (31 << 10) | (17 << 5) | 17)     # lsr w17, w17, #1: ceil(cap / 2)
    st.b('have')
    st.label('s70'); st.w(MOVZW(16, 7)); st.w(0x1B000000 | (16 << 16) | (31 << 10) | (22 << 5) | 17)   # mul w17, w22, w16
    st.w(0x11000000 | (9 << 10) | (17 << 5) | 17); st.w(MOVZW(16, 10))   # add w17, w17, #9
    st.w(0x1AC00800 | (16 << 16) | (17 << 5) | 17)                 # udiv w17, w17, w16: ceil(cap * 7 / 10)
    st.b('have')
    st.label('s35'); st.w(MOVZW(16, 35)); st.w(0x1B000000 | (16 << 16) | (31 << 10) | (22 << 5) | 17)   # mul w17, w22, w16
    st.w(0x11000000 | (99 << 10) | (17 << 5) | 17); st.w(MOVZW(16, 100))   # add w17, w17, #99
    st.w(0x1AC00800 | (16 << 16) | (17 << 5) | 17)                 # udiv w17, w17, w16: ceil(cap * 35 / 100)
    st.label('have'); st.w(CMPW(17, 1)); st.bcond(2, 'clamped'); st.w(MOVZW(17, 1))   # at least the leader's place
    st.label('clamped'); st.w(0x6B000000 | (22 << 16) | (17 << 5) | 31); st.bcond(2, 'noop')   # cmp w17, w22: no shrink, the original cap
    st.w(0x2A000000 | (17 << 16) | (31 << 5) | 22)                  # mov w22, w17: the scaled cap
    dcount(0x224)                                                   # eligible attempts
    st.w(ow); st.bcond(3, 'refill')                                 # cmp w21, w22: under the scaled cap, the refill throttle decides
    dcount(0x228)                                                   # scaled refusals: the game's own b.hs refuses this spawn
    st.b('done')
    st.label('leader'); dcount(0x22C); st.b('done')
    st.label('ally'); dcount(0x230); st.b('done')
    st.label('noop'); dcount(0x234); st.b('refill')
    # Refill throttle (the launcher's DM_OPW4_REFILL, mask at state +0x238, attempt counter +0x23c): the per-group cap alone
    # feels weak when many groups each refill instantly, so a mask of 1 lets one member spawn in two attempts and 3 one in
    # four, spreading refills (and the first fill) over time; a refused attempt returns through the game's own b.hs path
    # (w21 = w22 makes the comparison refuse) and both spawn loops retry it. Leader/player-side/scripted spawns never pass
    # here. Kill-count missions refill slower; a scripted wave that must field N members at once is delayed, not blocked
    st.label('refill'); st.adrp(16, STATE); st.w(LDRW(17, 16, 0x238)); st.cbz(17, 'done')
    st.w(LDRW(17, 16, 0x23C)); st.w(0x11000400 | (17 << 5) | 17); st.w(0xB9000000 | ((0x23C // 4) << 10) | (16 << 5) | 17)
    st.w(LDRW(16, 16, 0x238)); st.w(0x6A000000 | (16 << 16) | (17 << 5) | 31); st.bcond(0, 'done')   # tst counter, mask: every (mask+1)th attempt passes
    st.w(0x2A000000 | (22 << 16) | (31 << 5) | 21); dcount(0x228)   # mov w21, w22: the comparison at done refuses this attempt
    st.label('done'); st.w(LDP_POST(16, 17, 31, 16)); st.w(ow)
    st.items.append(('b', 'out')); st.label('out')
    start = st.emit_all(); emit(B(here(), 0x91154))
    fs_put(0x91150, [B(0x91150, start)], 'enemy density: the active cap of an enemy member spawn (byte[group+0x1a]) scaled by the launcher choice (state +0x220: 100 original, 70, 50, 35); the leader and the player side always passes')
    ctx.capabilities.add('OPW4_DENSITY')
    # The 60 Hz selection, switchable at launch through the frame-rate target: the stubs read the host's target
    # (state +0x0, the float DM_FPS_TARGET / fps_target writes there) and run the 60 Hz word only at 60; at 30 the
    # game's own instruction runs, so the original 30 Hz timing is kept whole. The game has its own frame-rate mode
    # table (main+0x165acd0, entries {fps, step, interval, counterStep, maxDt}: mode 0 = 60 Hz, step 1/60, interval
    # 1, counter step 1; mode 1 = 30 Hz, step 1/30, interval 2, counter step 2); battle scenes select mode 1 at
    # 0x22b434 and everything else (the present interval through applyInterval, the counter step, the dt clamp, the
    # frame-unit counters) derives from the mode, so keeping mode 0 selects 60 Hz the way Persona 5 Strikers does.
    # The KIDS frame task (0xec3150) waits freq/(fps+1) from its FrameParam (the stored fps-1 convention: csinc adds
    # 1) and steps the clock by a scene step field ([x21+0x34]) whose writer was not traced; the task stubs pin the
    # divisor to 60 and the step to the fixed 1/60 (Age of Calamity's fixed-step model), bypassing that field. The
    # wrapper saves x16/x17 and sets no flags (eor + cbz), so a site keeps its registers and flags either way; the
    # sites' own destination registers (w1, w8) are written by both paths, as the original instructions write them.
    PUSH1617, POP1617 = STP_PRE(16, 17, 31, -16), LDP_POST(16, 17, 31, 16)
    def fps_head():
        emit(PUSH1617); emit(ADRP(16, here(), STATE)); emit(LDRW(16, 16, 0)); emit(MOVZW(17, 0x4270, 1))
        emit(0x4A000000 | (17 << 16) | (16 << 5) | 16)   # eor w16, w16, w17: zero exactly at a 60 fps target (60.0f = 0x42700000)
    def fps_word(site, orig, word60, why):
        ow = orig_word(site, orig)
        start = here(); fps_head()
        emit(CBZW(16, here(), start + 36)); emit(POP1617); emit(ow); emit(B(here(), site + 4))
        emit(POP1617); emit(word60); emit(B(here(), site + 4))
        fs_put(site, [B(site, start)], why)
    fps_word(0x22B434, 'e1030032', 0x2A1F03E1, '60 fps (frame-rate target 60): battle scenes select frame-rate mode 0 (60 Hz) instead of mode 1 (30 Hz)')
    fps_word(0xEC3358, 'c83240b9', 0x52800768, '60 fps: the frame task wait divisor is 60 (mov w8, #59; the stored fps-1 convention, csinc adds 1)')
    fps_word(0x888B34, '080140b9', 0x52800768, '60 fps: FrameParam FramePerSecond is 59 (fps-1) regardless of scene data')
    # 0xec341c: cbz x21, 0xec3430 (skip the scene step field when there is none) becomes unconditional at 60
    fs_site(0xEC341C, 'b50000b4')
    start = here(); fps_head()
    emit(CBZW(16, here(), start + 36)); emit(0xB4000000 | ((((start + 36 - here()) // 4) & 0x7FFFF) << 5) | 21)   # cbz x21, the 60 Hz exit
    emit(POP1617); emit(B(here(), 0xEC3420))
    emit(POP1617); emit(B(here(), 0xEC3430))
    fs_put(0xEC341C, [B(0xEC341C, start)], '60 fps: the frame task step skips the scene step field [x21+0x34] (its writer was not traced)')
    # 0xec3434: tbnz w25, #0, 0xec344c (the fixed-step path) becomes unconditional at 60
    fs_site(0xEC3434, 'd9000037')
    start = here(); fps_head()
    emit(CBZW(16, here(), start + 44)); emit(0x12000000 | (25 << 5) | 16)   # and w16, w25, #1: the tbnz test without flags
    emit(CBZW(16, here(), start + 36)); emit(B(here(), start + 44))
    emit(POP1617); emit(B(here(), 0xEC3438))
    emit(POP1617); emit(B(here(), 0xEC344C))
    fs_put(0xEC3434, [B(0xEC3434, start)], '60 fps: the frame task step is the fixed 1/60, not the measured dt')
    # The render scale (state +0x10, float written by the loader: DM_RENDER_SCALE, 1.0 by default). KTGL sizes its 3D
    # views from a base size times a scale: the setter at main+0x49bd40 stores {scale, scale, 1600, 900} into the
    # graphics object (+0x240/+0x244 floats, +0x248/+0x24c ints), called from the scene state machine
    # (main+0x217f10, main+0x218350) with the scale from main+0x24a4e0 (1.0, or 0.8 / 0.68 by mode and perf flags;
    # the iPhone sessions measured 1600x900 render targets in both modes, the scale staying 1.0). The stub multiplies
    # both scales by the host's factor, so 1.0 keeps the game's size and its own scaling, and 0.75 renders 1200x675
    # (960x540 at the game's 0.8, 816x459 at 0.68). s2, s3, x16 and the flags are dead at the setter (a leaf whose
    # arguments are s0/s1/w1/w2/x0; FP v0-v7 are caller-saved, and no branch lands inside it)
    ow = orig_word(0x49BD40, '004002bd')
    st = Stub(ctx)
    st.adrp(16, STATE); st.w(LDRS(2, 16, 0x10)); st.w(FCMP0(2)); st.bcond(13, 'orig')   # render scale; not set (<= 0): the game's scale
    st.w(FMOV1(3)); st.w(FCMPR(2, 3)); st.bcond(0, 'orig')                              # 1.0: the game's scale
    st.w(FMUL(0, 0, 2)); st.w(FMUL(1, 1, 2))                                            # the host's factor on both axes
    st.label('orig'); st.w(ow)
    st.items.append(('b', 'out')); st.label('out')
    start = st.emit_all(); emit(B(here(), 0x49BD44))
    fs_put(0x49BD40, [B(0x49BD40, start)], 'render scale: the KTGL view scale times the host render scale (state +0x10; 1.0 = the game\'s 1600x900)')
    ctx.render_scale = 1
    # The host dynamic resolution (DM_DYN_SCALE, hle_nvn.c): the host writes the render scale (state +0x10) from
    # the measured GPU time, but the game calls the setter only from its scene state machine (on scene changes
    # and, in some states, once a second of accumulated time), so a changed factor would wait for the game's
    # next call. This stub runs at the scene update's entry (main+0x217e20, whose dispatch reaches every setter
    # site): it recomputes the scale the setter would store (the producer's scale times the host factor, the
    # setter stub's own arithmetic) and, when that differs from the graphics object's stored scale (+0x240),
    # runs the game's own apply sequence (producer, setter, then 0x302910/0x302930, which write the view
    # parameter and notify the rebuild) so the new size takes the next frame. Stateless: the stored scale is
    # the record of what was applied, and the recomputation is bit-identical to the setter stub's multiply.
    # The graphics object is reached the way the setter sites reach it ([[0x1e7d370]+0x48]); before the game
    # has set a view size (the stored base width +0x248 is not 1600) the stub does nothing and the game's
    # first setter call establishes the size. x0/x1/x19/x30 are saved and restored; the calls clobber only
    # caller-saved registers, and the flags are dead at a function entry.
    ow = orig_word(0x217E20, 'f44fbea9')
    st = Stub(ctx)
    st.w(STP_PRE(0, 1, 31, -64)); st.w(STRX(30, 31, 2)); st.w(STRX(19, 31, 3))   # save x0/x1/x30/x19; scratch at sp+0x20
    st.adrp(19, 0x1E7D000); st.w(LDRX(19, 19, 0x370 // 8)); st.cbzx(19, 'done'); st.w(LDRX(19, 19, 0x48 // 8)); st.cbzx(19, 'done')
    st.w(LDRW(16, 19, 0x248)); st.w(CMPW(16, 0x640)); st.bcond(1, 'done')        # no view size set yet: the game's first setter call establishes it
    st.w(ADDI(0, 31, 0x20)); st.w(ADDI(1, 31, 0x24)); st.bl(0x24A4E0)            # the producer: the game's scale (1.0 / 0.8 / 0.68, or the tier override below)
    st.w(LDRS(0, 31, 0x20))
    st.adrp(16, STATE); st.w(LDRS(2, 16, 0x10)); st.w(FCMP0(2)); st.bcond(13, 'have')   # the setter stub's arithmetic: not set (<= 0) or 1.0 keeps the game's scale
    st.w(FMOV1(3)); st.w(FCMPR(2, 3)); st.bcond(0, 'have')
    st.w(FMUL(0, 0, 2))
    st.label('have'); st.w(LDRS(1, 19, 0x240)); st.w(FCMPR(0, 1)); st.bcond(0, 'done')   # already applied
    st.w(LDRS(0, 31, 0x20)); st.w(LDRS(1, 31, 0x24)); st.w(MOVX(0, 19)); st.w(MOVZW(1, 0x640)); st.w(MOVZW(2, 0x384)); st.bl(0x49BD40)
    st.w(MOVZW(0, 0)); st.bl(0x302910); st.w(MOVW(1, 0)); st.w(MOVZW(0, 2)); st.bl(0x302930)   # the setter sites' own follow-up: view parameter 2, rebuild notified
    st.label('done'); st.w(LDRX(30, 31, 2)); st.w(LDRX(19, 31, 3)); st.w(LDP_POST(0, 1, 31, 64)); st.w(ow)
    st.items.append(('b', 'out')); st.label('out')
    start = st.emit_all(); emit(B(here(), 0x217E24))
    fs_put(0x217E20, [B(0x217E20, start)], 'dynamic resolution apply: at the scene update, a changed host render scale (state +0x10) re-runs the game\'s view-size sequence (producer, setter, rebuild notify) for the next frame')
    # The tier override the host dynamic resolution's deepest step uses (state +0x44, hle_nvn.c): while it holds
    # a scale, the producer returns it instead of the game's own tier (1.0, or 0.8 / 0.68 by the mode getter
    # 0x549630 and the perf flags +0x54c/+0x550, which stay at 1.0 on the iPhone). The host sets it to 0.68
    # only when the render scale is at its floor and the GPU still misses its budget, so the game's own
    # coarsest tier extends the host's range (0.40 x 0.68 = 0.27) in the heaviest instants; 0 keeps the
    # game's tiers. x16/s2 and the flags are dead at the producer's entry (its arguments are the two output
    # pointers, kept).
    ow = orig_word(0x24A4E0, 'f44fbea9')
    STRS = lambda t, n, off: 0xBD000000 | ((off // 4) << 10) | (n << 5) | t
    st = Stub(ctx)
    st.adrp(16, STATE); st.w(LDRS(2, 16, 0x44)); st.w(FCMP0(2)); st.bcond(13, 'orig')
    st.w(STRS(2, 0, 0)); st.w(STRS(2, 1, 0)); st.w(0xD65F03C0)   # the override scale on both axes; ret
    st.label('orig'); st.w(ow)
    st.items.append(('b', 'out')); st.label('out')
    start = st.emit_all(); emit(B(here(), 0x24A4E4))
    fs_put(0x24A4E0, [B(0x24A4E0, start)], 'dynamic resolution tier: the host tier override (state +0x44) replaces the game\'s view-scale tier (1.0 / 0.8 / 0.68) while set')
    ctx.capabilities.add('DYN_SCALE')
    ctx.capabilities.add('OPW4_CHEATS')

FRAME_STEP = {'d50e5061674139a110c499067b2933c2': frame_step}

# How general each patch is and could be (dm/tools/docs_patches.py "Binding", listed in docs/agents/game-patches.md): what, its binding now, the loosest it could have (goal),
# purpose, why; blocked or kept: why the gap stays open (cannot close yet, or left open on purpose); checked: what was checked on game files (else a judgement)
BINDING = [
    {'what': 'the fourteen launcher cheat stubs (the published 1.8.7 cheat file\'s cave bodies at their hook sites)', 'now': 'build', 'goal': 'build', 'purpose': 'runtime',
     'why': "the cheat file is written for this build (its build ID is this main's), and its hooks are fixed addresses in it; the stubs assert the original bytes, so no other build can take them",
     'checked': '1.8.7 main: every hook\'s original instruction, cave body and register liveness (x16/w17 free, x20 live at the break hook) read by disassembly; the all-coins cave\'s five words share one address in the source'},
    {'what': 'the enemy density stub (the member spawn cap comparison at 0x91150 scaled by the launcher choice)', 'now': 'build', 'goal': 'build', 'purpose': 'frame rate',
     'why': "the spawn entry, its group layout (side byte +0xc, active cap +0x1a, member slots) and the named/soldier allocator split are this build's fixed addresses; the stub asserts the comparison's original bytes, and at the original choice it runs that comparison unchanged, so the game's own density is kept whole",
     'checked': '1.8.7 main: the group init at 0x8f550 (side, member target 7, cap 8), the spawn at 0x910e0 and its two caller loops, slot 0 to the named allocator 0x99390 and slots above 0 to the soldier allocator 0x9e300 (pool class >= 4), and scripted named spawns bypassing the entry, read by disassembly; the non-zero side values beyond enemy are not enumerated, so a neutral group would scale too (the counters and one device battle judge it)'},
    {'what': 'the 60 Hz selection stubs (the frame-rate mode, the frame task divisor and step, the FrameParam rate)', 'now': 'build', 'goal': 'build', 'purpose': 'frame rate',
     'why': "the mode table, its selectors and the frame task are this build's fixed addresses; the stubs assert the original bytes, and at a 30 fps target they run the original instructions, so the selection is the launcher's frame-rate choice",
     'checked': '1.8.7 main: the mode table at 0x165acd0, setMode and its two callers, the frame task wait and step selection, and the present-interval chain read by disassembly (the scene step field\'s writer not traced, bypassed by the stub)'},
    {'what': 'the render scale stub (the KTGL view scale setter at 0x49bd40, multiplied by the host render scale)', 'now': 'build', 'goal': 'build', 'purpose': 'rendering',
     'why': "the setter, its four call sites and the scale producer are this build's fixed addresses; the stub asserts the setter's original bytes, and at a host scale of 1.0 it runs the original store, so the game's own scaling (1.0 / 0.8 / 0.68 over the 1600x900 base) is kept whole",
     'checked': '1.8.7 main: the setter at 0x49bd40 and its four callers (0x217f54, 0x218574, 0x218660, 0x2186e4), the scale producer at 0x24a4e0 and its 1.0 / 0.8 / 0.68 constants, and the device config size at 0x27e4e4 read by disassembly; iPhone first-test logs show 1600x900 render targets in both modes'},
    {'what': 'the dynamic resolution apply stub (the scene update entry at 0x217e20 re-running the view-size sequence when the host render scale changes)', 'now': 'build', 'goal': 'build', 'purpose': 'rendering',
     'why': "the scene update, the producer, the setter and its rebuild follow-ups (0x302910/0x302930) are this build's fixed addresses; the stub asserts the update entry's original bytes, does nothing before the game has set a view size, and at an unchanged scale runs only the producer and a compare, so the game's own size changes keep their timing",
     'checked': '1.8.7 main: the update dispatch at 0x217e20 reaching every setter site (0x218350 directly, 0x217f10 by the 0x218444 tail call), the setter cadence (state changes and the +0x124 one-second accumulator in states above 0x22), and the follow-ups\' parameter write and rebuild notify read by disassembly'},
    {'what': 'the dynamic resolution tier stub (the scale producer at 0x24a4e0 returning the host tier override)', 'now': 'build', 'goal': 'build', 'purpose': 'rendering',
     'why': "the producer and its tier inputs (the mode getter 0x549630, the perf flags +0x54c/+0x550) are this build's fixed addresses; the stub asserts the producer's original bytes, and with no override set it runs the original prologue, so the game's own tiers (1.0 / 0.8 / 0.68) are kept whole",
     'checked': '1.8.7 main: the producer\'s tier decision and its four call sites read by disassembly; iPhone logs show the scale staying 1.0 (1600x900 targets, 960x540 only as 0.75 x 0.8 in the v2 session)'},
]
