# One Piece: Pirate Warriors 4 (010089C00DA6A000): the rewriter's patches of this game's own builds. dm/tools/patch_nso.py loads every profile's patches.py and applies those of a module's NSO build ID;
# CUTS, OBS and FRAME_STEP as described there ("Registered patches"). Patches of Nintendo SDK module builds are in dm/tools/sdk_patches.py
import struct
from nso_asm import ADRP, B, Stub, LDRW

# 1.8.7 (v1179648): the launcher's fourteen cheats as build-time stubs. The cheats are the published Atmosphere cheat file
# for this build (build ID D50E5061674139A1, which is this main's build ID): code-cave bodies called from hooks in main,
# plus four single-instruction writes. The iPhone's signed code pages refuse the cheat VM's run-time text writes
# (hle_cheats.c turns such a cheat off there), so each cheat is a stub: while its switch is on it runs the cave body,
# while off the game's own instruction (state +0xc0 + 4*(slot-1), written by the host from DM_CHEAT_SLOT1..14,
# loader.c; settings.tsv rows default off). The cave bodies are transplanted word for word, their internal branches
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
# restores x20 around that body. The frame step paces nothing: the game's KIDS task waits out 1/30 s itself, so the
# cap stays the game's 30 until its 60 Hz settings are selected the way Persona 5 Strikers does (README.md).
def frame_step(ctx):
    here, emit, fs_site, fs_put, STATE = ctx.here, ctx.emit, ctx.site, ctx.put, ctx.state
    PUSH16, POP16, RET = 0xF81F0FF0, 0xF84107F0, 0xD65F03C0   # str x16,[sp,#-16]! / ldr x16,[sp],#16 / ret
    PUSH20, POP20 = 0xF81F0FF4, 0xF84107F4                     # str x20,[sp,#-16]! / ldr x20,[sp],#16
    def orig_word(site, orig):
        fs_site(site, orig); return struct.unpack('<I', bytes.fromhex(orig))[0]
    def cheat(slot, site, orig, body, why, ret=False, save_x20=False):
        ow = orig_word(site, orig)
        st = Stub(ctx)
        st.w(PUSH16); st.adrp(16, STATE); st.w(LDRW(16, 16, 0xC0 + 4 * (slot - 1))); st.cbz(16, 'orig'); st.w(POP16)
        if save_x20: st.w(PUSH20)
        for w in body: st.w(w)
        if save_x20: st.w(POP20)
        if ret:
            st.w(RET); st.label('orig'); st.w(POP16); st.w(ow)
        else:
            st.b('back'); st.label('orig'); st.w(POP16); st.w(ow); st.label('back')
        st.items.append(('b', 'out')); st.label('out')
        start = st.emit_all(); emit(B(here(), site + 4))
        fs_put(site, [B(site, start)], why)
    # The side flag the battle cheats read: [x21+8] -> +0x2b0 -> +0x118 -> +0xf0 -> byte +0x232 (0 = the player's side)
    SIDE = [0xF94006A0, 0xF9415800, 0xF9408C00, 0xF9407800, 0x3948C800, 0x7100001F]   # ldr chain; ldrb w0,[x0,#0x232]; cmp w0,#0
    cheat(1, 0x38534, 'a01240f9', SIDE + [0x54000060, 0xF94012A0, 0xB9402401, 0xF94012A0],
          'cheat (launcher switch 1): one-hit kill: the damage value becomes the target\'s HP field ([x21+0x20]+0x24) on the enemy side')
    cheat(2, 0x38530, '6101381e', SIDE + [0x54000041, 0x1E2703EB, 0x1E380161],
          'cheat (launcher switch 2): HP does not decrease: the damage float is zeroed on the player\'s side before fcvtzs')
    cheat(3, 0x198E8, '004940bd', [0xBD404900, 0xBD004500],
          'cheat (launcher switch 3): stamina stays full: the getter also writes the max ([x8+0x48]) back to the current value ([x8+0x44])')
    cheat(4, 0x3E2B4, '2018201e', [0xBD401901, 0xBD001D01, 0x1E201820],
          'cheat (launcher switch 4): special gauge full: the gauge ratio getter writes the max ([x8+0x18]) to the current value ([x8+0x1c]) first')
    cheat(5, 0x375A4, '2138281e', [0xF9400674, 0xF9415A94, 0xF9408E94, 0xF9407A94, 0x3948CA94, 0x7100029F, 0x54000040, 0x1E204008, 0x1E283821],
          'cheat (launcher switch 5): one-hit break: on the enemy side the shield damage becomes the shield max (s8 = s0) before fsub', save_x20=True)
    cheat(6, 0x3A314, '0038211e', [0xF9400660, 0xF9415800, 0xF9408C00, 0xF9407800, 0x3948C800, 0x7100001F, 0x54000041, 0x1E213800],
          'cheat (launcher switch 6): enemy dizziness does not recover: the decay fsub runs only on the player\'s side')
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
    ctx.capabilities.add('OPW4_CHEATS')

FRAME_STEP = {'d50e5061674139a110c499067b2933c2': frame_step}

# How general each patch is and could be (dm/tools/docs_patches.py "Binding", listed in docs/agents/game-patches.md): what, its binding now, the loosest it could have (goal),
# purpose, why; blocked or kept: why the gap stays open (cannot close yet, or left open on purpose); checked: what was checked on game files (else a judgement)
BINDING = [
    {'what': 'the fourteen launcher cheat stubs (the published 1.8.7 cheat file\'s cave bodies at their hook sites)', 'now': 'build', 'goal': 'build', 'purpose': 'runtime',
     'why': "the cheat file is written for this build (its build ID is this main's), and its hooks are fixed addresses in it; the stubs assert the original bytes, so no other build can take them",
     'checked': '1.8.7 main: every hook\'s original instruction, cave body and register liveness (x16/w17 free, x20 live at the break hook) read by disassembly; the all-coins cave\'s five words share one address in the source'},
]
