# River City: Rival Showdown (0100C0401921A000): the rewriter's patches of this game's own builds. dm/tools/patch_nso.py loads every profile's patches.py and applies those of a module's NSO build ID;
# CUTS, OBS and FRAME_STEP as described there ("Registered patches"). Patches of Nintendo SDK module builds are in dm/tools/sdk_patches.py
import struct
from nso_asm import B, BL, Stub, LDRW, LDRX, MOVW, MOVX, MOVZW, MOVKW, STP_PRE, LDP_POST

# 1.0.3 (v196608): the launcher's fourteen cheats as build-time stubs. The cheats are the published Atmosphere cheat file
# for this build (build ID BA3120C94C4B386E, which is this main's build ID): code-cave bodies called from hooks in main,
# plus single-instruction writes. The iPhone's signed code pages refuse the cheat VM's run-time text writes
# (hle_cheats.c turns such a cheat off there), so each cheat is a stub: while its switch is on it runs the cave body,
# while off the game's own instruction (state +0xc0 + 4*(slot-1), written by the host from DM_CHEAT_SLOT1..14,
# loader.c; settings.tsv rows default off). The cave bodies are transplanted word for word, their final branch back
# becoming the stub's; the wrapper saves and restores x16 (x16/x17 for the tiered stubs) and touches no flags, so a
# site keeps its registers either way. fs_site asserts each site's original bytes at patch time, so a build whose
# bytes differ gets no cheat stub at all (the patch aborts rather than writing over unknown code). The cheat VM leaves
# a stubbed cheat to its stub (hle_cheats.c, the RCRS_CHEATS fixup). The multiplier families (exp, speed, damage)
# share one site each: their stubs read the family's slots highest first, so the highest switch on wins; the
# one-hit kill shares the damage site and wins over every damage tier. The damage family alone does not run its
# cave body at the cave's site: the cave scales CActorParameter::SetDamage's subtraction for every victim, which
# killed the player with his own one-hit kill, so its stub hooks the ActorControl::SetDamage call instead and
# scales the damage argument only for non-player victims (damage_call below). The money body writes w20, which the hook's
# function may still use, so its stub saves and restores x20 around the body. The game steps natively at 60 Hz
# (README.md), so there is no frame-step selection here; FRAME_STEP carries the cheat stubs alone.
def frame_step(ctx):
    here, emit, fs_site, fs_put, STATE = ctx.here, ctx.emit, ctx.site, ctx.put, ctx.state
    PUSH16, POP16 = 0xF81F0FF0, 0xF84107F0                     # str x16,[sp,#-16]! / ldr x16,[sp],#16
    PUSH20, POP20 = 0xF81F0FF4, 0xF84107F4                     # str x20,[sp,#-16]! / ldr x20,[sp],#16
    PUSH1617, POP1617 = STP_PRE(16, 17, 31, -16), LDP_POST(16, 17, 31, 16)
    def orig_word(site, orig):
        fs_site(site, orig); return struct.unpack('<I', bytes.fromhex(orig))[0]
    def cheat(slot, site, orig, body, why, save_x20=False):
        ow = orig_word(site, orig)
        st = Stub(ctx)
        st.w(PUSH16); st.adrp(16, STATE); st.w(LDRW(16, 16, 0xC0 + 4 * (slot - 1))); st.cbz(16, 'orig'); st.w(POP16)
        if save_x20: st.w(PUSH20)
        for w in body: st.w(w)
        if save_x20: st.w(POP20)
        st.b('back'); st.label('orig'); st.w(POP16); st.w(ow); st.label('back')
        st.items.append(('b', 'out')); st.label('out')
        start = st.emit_all(); emit(B(here(), site + 4))
        fs_put(site, [B(site, start)], why)
    def tier(site, orig, tiers, why):
        # tiers: [(slot, body)] highest priority first; the first slot on runs its body, none on runs the game's word
        ow = orig_word(site, orig)
        st = Stub(ctx)
        st.w(PUSH1617); st.adrp(16, STATE)
        for slot, body in tiers:
            st.w(LDRW(17, 16, 0xC0 + 4 * (slot - 1))); st.cbz(17, f'next{slot}'); st.w(POP1617)
            for w in body: st.w(w)
            st.b('back'); st.label(f'next{slot}')
        st.w(POP1617); st.w(ow); st.label('back')
        st.items.append(('b', 'out')); st.label('out')
        start = st.emit_all(); emit(B(here(), site + 4))
        fs_put(site, [B(site, start)], why)
    def damage_call():
        # The damage tiers hook ActorControl::SetDamage's call to CActorParameter::SetDamage (0x17b86c0), not the
        # subtract inside it: the published cave bodies scale the subtraction for every victim, so the player died
        # to his own one-hit kill. At the call, x19 is the ActorControl, [x19,#0x2e8] its CActorParameter and the
        # damage is at [x29,#0x1c]. The stub asks the game's own ActorControl::get_IsPlayer (0x17af030, a tail
        # call to CObjectControl::IsFlag(62)): a player victim takes the unscaled damage (0 while switch 1, HP
        # does not decrease, is on, so the death check after the call cannot fire); any other victim takes the
        # tier's damage (one-hit kill passes get_HP's clamped HP). CActorParameter::SetDamage's only other
        # caller is a scripted enemy-death sync that already passes max HP, so it needs no scaling.
        site = 0x17B86C0
        orig_word(site, '64ca0d94')
        def slot_off(slot): return 0xC0 + 4 * (slot - 1)
        def lslw(d, n, shift): return 0x53000000 | (((32 - shift) & 31) << 16) | (((31 - shift) & 31) << 10) | (n << 5) | d
        st = Stub(ctx)
        def bl(target): st.w(BL(here() + 4 * len(st.items), target))
        st.w(PUSH1617); st.adrp(16, STATE)
        for slot in (14, 13, 12, 11):
            st.w(LDRW(17, 16, slot_off(slot))); st.cbz(17, f'none{slot}'); st.b('test'); st.label(f'none{slot}')
        st.w(POP1617); st.b('call')
        st.label('test'); st.w(POP1617); st.w(MOVX(0, 19)); bl(0x17AF030); st.cbz(0, 'enemy')
        st.w(LDRW(1, 29, 0x1C)); st.adrp(16, STATE); st.w(LDRW(16, 16, slot_off(1))); st.cbz(16, 'call'); st.w(MOVW(1, 31)); st.b('call')
        st.label('enemy'); st.w(LDRW(1, 29, 0x1C)); st.adrp(16, STATE)
        st.w(LDRW(17, 16, slot_off(14))); st.cbz(17, 't13')
        st.w(LDRX(0, 19, 0x2E8 // 8)); st.w(MOVX(1, 31)); bl(0x1B28F60); st.w(MOVW(1, 0)); st.b('call')
        st.label('t13'); st.w(LDRW(17, 16, slot_off(13))); st.cbz(17, 't12'); st.w(lslw(1, 1, 3)); st.b('call')
        st.label('t12'); st.w(LDRW(17, 16, slot_off(12))); st.cbz(17, 't11'); st.w(lslw(1, 1, 2)); st.b('call')
        st.label('t11'); st.w(lslw(1, 1, 1))
        st.label('call'); st.w(LDRX(0, 19, 0x2E8 // 8)); st.w(MOVX(2, 31)); bl(0x1B2B050)
        st.items.append(('b', 'out')); st.label('out')
        start = st.emit_all(); emit(B(here(), site + 4))
        fs_put(site, [B(site, start)], 'cheats (launcher switches 11/12/13/14): damage x2 / x4 / x8 and one-hit kill, scaled only when the victim is not a player (ActorControl::get_IsPlayer); a player victim takes the unscaled damage, or 0 while switch 1 is on')
    # The HP/SP setters load the current value ([x0,#0x4c] / [x0,#0x50]), clamp it through 0x215d6f0 against
    # [x8,#0x20]+[x19,#0xd4] (the max), and store it back; the cave first writes the max field over the current one
    cheat(1, 0x1B28F7C, '004c40b9', [0xA9376BF9, 0xB940D419, 0xB9004C19, 0xB9404C00, 0xA9776BF9],
          'cheat (launcher switch 1): HP does not decrease: the current HP ([x0,#0x4c]) is set to the max ([x0,#0xd4]) before the setter reads it')
    cheat(2, 0x1B29350, '005040b9', [0xA9376BF9, 0xB940D819, 0xB9005019, 0xB9405000, 0xA9776BF9],
          'cheat (launcher switch 2): SP does not decrease: the current SP ([x0,#0x50]) is set to the max ([x0,#0xd8]) before the setter reads it')
    cheat(3, 0x1AF398C, '01050051', [0x51000101],
          'cheat (launcher switch 3): level points do not decrease: the spend subtracts 0 instead of 1')
    cheat(4, 0x19DA7D4, '74b200b9', [MOVZW(20, 0x967F), MOVKW(20, 0x98, 1), 0xB900B274],
          'cheat (launcher switch 4): money max on use: the money field ([x19,#0xb0]) becomes 9999999 where the game stores the spent amount', save_x20=True)
    cheat(5, 0x19DDCC4, '0801154b', [0x4B1F0108],
          'cheat (launcher switch 5): items do not decrease: the use subtracts 0 from the count ([x22,#0x14])')
    tier(0x176B760, '0801140b', [(7, [0x0B141108]), (6, [0x0B140908])],
         'cheats (launcher switches 6/7): exp x8 / x16: the gained exp (w20) is added shifted left 2 / 4')
    # The speed site loads a stored factor ([x19,#0x90]) after computing a clamped ratio in s0; the cave writes
    # the constant 1.0 / 2.0 / 3.0 over that factor (fmov immediate) and reloads it
    tier(0x17B62E4, '699240bd', [(10, [0x1E211009, 0xBD009269, 0xBD409269]), (9, [0x1E201009, 0xBD009269, 0xBD409269]), (8, [0x1E2E1009, 0xBD009269, 0xBD409269])],
         'cheats (launcher switches 8/9/10): speed up 1/2/3: the stored speed factor ([x19,#0x90]) becomes 1.0 / 2.0 / 3.0')
    damage_call()
    ctx.capabilities.add('RCRS_CHEATS')

FRAME_STEP = {'ba3120c94c4b386eb074dd6870397ea2': frame_step}

# How general each patch is and could be (dm/tools/docs_patches.py "Binding", listed in docs/agents/game-patches.md): what, its binding now, the loosest it could have (goal),
# purpose, why; blocked or kept: why the gap stays open (cannot close yet, or left open on purpose); checked: what was checked on game files (else a judgement)
BINDING = [
    {'what': 'the fourteen launcher cheat stubs (the published 1.0.3 cheat file\'s cave bodies at their hook sites, the multiplier families tiered by slot priority)', 'now': 'build', 'goal': 'build', 'purpose': 'runtime',
     'why': "the cheat file is written for this build (its build ID is this main's), and its hooks are fixed addresses in it; the stubs assert the original bytes, so no other build can take them",
     'checked': '1.0.3 main: every hook\'s original instruction, cave body and surrounding register use read by disassembly (the HP/SP setters and their clamp call, the exp add, the speed factor load and the cave\'s 1.0/2.0/3.0 constants, the damage subtract and its second clamp); the money hook\'s w20 saved around the body; the rewritten main\'s eight stubs disassembled and matched to the cave bodies. The damage stub\'s player test is the game\'s own ActorControl::get_IsPlayer (metadata method 44722 at 0x17af030, a tail call to CObjectControl::IsFlag(62) over the m_Flags bit array at ActorControl+0xa0, field offsets from the metadata registration); CActorParameter::SetDamage has exactly two callers in the text (ActorControl::SetDamage and a scripted enemy-death sync), and the stub hooks the first'},
]
