init 999 python:
    _MOD_GOLD = 999999999
    _MOD_MAX_RANK = 5
    _MOD_MITSU_MAX_RANK = 20

    # Route New Game ("Start") through our mod selector so the player can jump straight to Mia's hot springs in Story-Only Mode.
    config.label_overrides["start"] = "mod_start_router"

    # Enable Wisp gallery debug button and keep all images & replays visible and unlocked.
    WISP_DEBUG_MODE = True

    def wisp_gallery_entry_visible(entry):
        return True

    def wisp_gallery_is_unlocked(key):
        return True

    def wisp_image_is_unlocked(key):
        return True

    def wisp_image_lock(key):
        return True

    def _mod_is_ru():
        try:
            return getattr(preferences, "language", None) == "russian"
        except Exception:
            return False

    # Guard add_partner_xp so max-rank partners (xp_to_next == 0) never re-arm rank_event_ready.
    _mod_orig_add_partner_xp = globals().get("add_partner_xp")

    def add_partner_xp(partner, amount):
        ps_map = getattr(store, "partner_state", None)
        if isinstance(ps_map, dict):
            ps = ps_map.get(partner)
            if not ps or int(ps.get("xp_to_next", 50) or 0) <= 0:
                return False
        if callable(_mod_orig_add_partner_xp):
            return _mod_orig_add_partner_xp(partner, amount)
        return False

    def _mod_unlock_all_gallery():
        try:
            if not hasattr(persistent, "flags") or persistent.flags is None:
                persistent.flags = {}
            mirror = getattr(store, "gallery_unlocked", None)
            if not isinstance(mirror, set):
                mirror = set()
                store.gallery_unlocked = mirror
            for e in globals().get("WISP_GALLERY_ENTRIES", []):
                k = e.get("key")
                if k is not None:
                    fk = e.get("_flag_key") or ("gallery_" + str(k))
                    persistent.flags[fk] = True
                    mirror.add(fk)
            for e in globals().get("WISP_IMAGE_ENTRIES", []):
                k = e.get("key")
                if k is not None:
                    fk = e.get("_flag_key") or ("imgallery_" + str(k))
                    persistent.flags[fk] = True
                    mirror.add(fk)
            for i in range(1, 20):
                fk = "imgallery_g{:03d}".format(i)
                persistent.flags[fk] = True
                mirror.add(fk)
            store._wisp_unlock_generation = getattr(store, "_wisp_unlock_generation", 0) + 1
            store._wisp_img_unlock_generation = getattr(store, "_wisp_img_unlock_generation", 0) + 1
            renpy.save_persistent()
        except Exception:
            pass

    def _mod_apply_cheats():
        try:
            # 1. Lots of money
            if int(getattr(store, "gold", 0) or 0) < 500000000:
                store.gold = _MOD_GOLD
                store.daily_gold_start = _MOD_GOLD

            # 2. Max partner ranks (girls & main partners)
            store.mitsu_rank_cap = _MOD_MITSU_MAX_RANK
            ps_map = getattr(store, "partner_state", None)
            if not isinstance(ps_map, dict):
                ps_map = {}
                store.partner_state = ps_map
            for pkey in ("nicole", "rat", "tyra", "balae", "ashura", "mia", "nero", "mitsu", "weiss"):
                ps = ps_map.get(pkey)
                if not isinstance(ps, dict):
                    ps = {}
                    ps_map[pkey] = ps
                target_rank = _MOD_MITSU_MAX_RANK if pkey == "mitsu" else _MOD_MAX_RANK
                if int(ps.get("rank", 1) or 1) < target_rank:
                    ps["rank"] = target_rank
                ps["xp"] = 50
                ps["xp_to_next"] = 0
                ps["rank_event_ready"] = False

            # Unlock and enable all Mitsu clerk perks
            clerk_reg = globals().get("clerk_perks")
            if isinstance(clerk_reg, dict):
                mp = getattr(store, "mitsu_perks", None)
                if not isinstance(mp, set):
                    mp = set(mp) if isinstance(mp, (list, tuple)) else set()
                    store.mitsu_perks = mp
                mp.update(clerk_reg.keys())
            store.mitsu_clerk_enabled = True
            store.mitsu_benefits_active = True
            store.mitsu_benefits_active_next = True

            # Max Weiss loyalty tier (Right Hand = Tier 4 >= 500,000)
            if int(getattr(store, "weiss_wlv", 0) or 0) < 500000:
                store.weiss_wlv = 500000

            # 3. Max affinities for all Person objects
            for pname in ("ash", "bal", "nic", "rat", "tyr", "mia"):
                pobj = getattr(store, pname, None)
                if pobj is not None and hasattr(pobj, "affinity"):
                    if int(getattr(pobj, "affinity", 0) or 0) < 100:
                        pobj.affinity = 100

            # 4. Max martial arts / techniques & techpoints
            store.techpoints = max(int(getattr(store, "techpoints", 0) or 0), 99)
            ml = globals().get("martial_lessons")
            if isinstance(ml, dict):
                tp = getattr(store, "training_progress", None)
                if not isinstance(tp, dict):
                    tp = {}
                    store.training_progress = tp
                tk = getattr(store, "techniques_known", None)
                if not isinstance(tk, set):
                    tk = set(tk) if isinstance(tk, (list, tuple)) else set()
                    store.techniques_known = tk
                for aid, sess in ml.items():
                    tp[aid] = int(getattr(sess, "days_to_master", 1) or 1)
                    gt = getattr(sess, "grants_tech", None)
                    if gt:
                        tk.add(gt)

            # 5. All Enterprise upgrades (includes PR Saintly -> rep cap 150, slots, rolls, yields)
            ent_reg = globals().get("enterprise_registry")
            if isinstance(ent_reg, dict):
                eo = getattr(store, "enterprise_owned", None)
                if not isinstance(eo, set):
                    eo = set(eo) if isinstance(eo, (list, tuple)) else set()
                    store.enterprise_owned = eo
                eo.update(ent_reg.keys())

            # 6. Max reputation (Saintly ceiling = 150)
            store.reputation = 150

            # 7. Max Heidel apothecary mastery, known combos, poison laws & studied herbs
            h_reg = globals().get("heidel_recipes_registry")
            if isinstance(h_reg, dict):
                hc = getattr(store, "heidel_known_combos", None)
                if not isinstance(hc, set):
                    hc = set(hc) if isinstance(hc, (list, tuple)) else set()
                    store.heidel_known_combos = hc
                hm = getattr(store, "heidel_mastery", None)
                if not isinstance(hm, dict):
                    hm = {}
                    store.heidel_mastery = hm
                sh = getattr(store, "studied_herbs", None)
                if not isinstance(sh, set):
                    sh = set(sh) if isinstance(sh, (list, tuple)) else set()
                    store.studied_herbs = sh
                for rk, rec in h_reg.items():
                    for ci, combo in enumerate(rec.get("combos", [])):
                        hc.add((rk, ci))
                        hm[(rk, ci)] = max(int(hm.get((rk, ci), 0) or 0), 100)
                        for h_id in combo.get("herbs", set()):
                            sh.add(h_id)
            h_laws = globals().get("HEIDEL_POISON_LAWS")
            if isinstance(h_laws, list):
                hl = getattr(store, "heidel_known_laws", None)
                if not isinstance(hl, set):
                    hl = set(hl) if isinstance(hl, (list, tuple)) else set()
                    store.heidel_known_laws = hl
                for law in h_laws:
                    if isinstance(law, dict) and law.get("key"):
                        hl.add(law["key"])

            # 8. Sync unlocked expeditions & seascapes so max-rank missions are available immediately
            ue = getattr(store, "unlocked_expeditions", None)
            if not isinstance(ue, set):
                ue = set(ue) if isinstance(ue, (list, tuple)) else set()
                store.unlocked_expeditions = ue
            for dict_name in ("expeditions", "seascapes"):
                d = globals().get(dict_name)
                if isinstance(d, dict):
                    ue.update(d.keys())

            # 9. Sync rank-based achievements silently (without altering story flags)
            if callable(globals().get("achievements_sync")):
                achievements_sync(silent=True)

            # 10. Unlock all gallery images and replay scenes
            _mod_unlock_all_gallery()
        except Exception:
            pass

    # Re-apply daily so money & stats stay maxed even after story events (e.g. Ch1 Pt2 gold seizure)
    _mod_orig_new_day = globals().get("partners_new_day_tick")
    if callable(_mod_orig_new_day):
        def partners_new_day_tick():
            _rv = _mod_orig_new_day()
            _mod_apply_cheats()
            return _rv

    # Unlock gallery flags at init as well (covers gallery opened before starting/loading)
    _mod_unlock_all_gallery()

    if _mod_apply_cheats not in config.start_callbacks:
        config.start_callbacks.append(_mod_apply_cheats)
    if _mod_apply_cheats not in config.after_load_callbacks:
        config.after_load_callbacks.append(_mod_apply_cheats)


label mod_start_router:
    $ gallery_recovery_done = True
    $ _mod_apply_cheats()
    $ cultured = True
    $ futanari_question = True
    scene bg wisp_realm
    with diss
    if _mod_is_ru():
        menu:
            "Начать с Миа (горячие источники) — только сюжет (футанари ON)":
                jump mod_mia_story_start
            "Начать с пролога — только сюжет (футанари ON)":
                jump mod_prologue_story_start
            "Обычный режим (магазин + сюжет, все читы MAX)":
                jump mod_normal_start
            "Открыть галерею (все 19 артов и 69 сцен)":
                jump mod_open_gallery_menu
    else:
        menu:
            "Start at Mia (Hot Springs) — Story Only (Futanari ON)":
                jump mod_mia_story_start
            "Start from Prologue — Story Only (Futanari ON)":
                jump mod_prologue_story_start
            "Free Play (Shop + Story, all cheats MAX)":
                jump mod_normal_start
            "Open Gallery (all 19 images & 69 scenes)":
                jump mod_open_gallery_menu


label mod_open_gallery_menu:
    $ _mod_unlock_all_gallery()
    scene bg wisp_realm
    with diss
    if _mod_is_ru():
        menu:
            "Галерея рисунков (Image Gallery)":
                call screen wisp_image_gallery
                jump mod_open_gallery_menu
            "Галерея сцен (Replay Gallery)":
                call screen wisp_realm_gallery
                jump mod_open_gallery_menu
            "Назад":
                jump mod_start_router
    else:
        menu:
            "Image Gallery":
                call screen wisp_image_gallery
                jump mod_open_gallery_menu
            "Replay Gallery":
                call screen wisp_realm_gallery
                jump mod_open_gallery_menu
            "Back":
                jump mod_start_router


label mod_choose_superior_being:
    if _mod_is_ru():
        menu:
            "Включить все сцены с футанари (Superior Being)?":
                $ superior_being = True
                $ renpy.notify(_("You have become a Superior Being."))
            "Только обычные футанари-сцены (Cultured)":
                $ superior_being = False
    else:
        menu:
            "Enable all futanari scenes (Superior Being)?":
                $ superior_being = True
                $ renpy.notify(_("You have become a Superior Being."))
            "Keep standard futanari scenes only (Cultured)":
                $ superior_being = False
    return


label mod_prologue_story_start:
    $ cultured = True
    $ futanari_question = True
    $ customer_mode = True
    $ _mod_apply_cheats()
    call mod_choose_superior_being from _mod_call_sup_prologue
    if renpy.has_label("prologue"):
        call prologue from _mod_call_prologue
    jump mod_story_only_continue


label mod_normal_start:
    $ cultured = True
    $ futanari_question = True
    $ customer_mode = False
    $ _mod_apply_cheats()
    if renpy.has_label("wisp_intro"):
        call wisp_intro from _mod_call_wisp_intro_mod
    if renpy.has_label("prologue"):
        call prologue from _mod_call_prologue_norm
    return


label mod_mia_story_start:
    $ cultured = True
    $ futanari_question = True
    $ prologue_completed = True
    $ customer_mode = True
    $ gallery_recovery_done = True
    $ _mod_apply_cheats()

    python:
        for _bk in ("ashura", "balae", "nicole", "rat", "tyra", "mia"):
            if callable(globals().get("mark_character_seen")):
                mark_character_seen(_bk)
        _entered = renpy.input(_("What is your name?"), length=32, default="Zeik")
        _entered = (_entered or "").strip() or "Zeik"
        name = _entered
        if not hasattr(persistent, "flags") or persistent.flags is None:
            persistent.flags = {}
        if name not in ("Player", "Zeik"):
            persistent.flags["player_name"] = name
        renpy.save_persistent()

    $ renpy.notify(_("You have become Cultured."))
    call mod_choose_superior_being from _mod_call_sup_mia

    scene 081
    with diss
    if renpy.has_label("scene_mia_ch1_hotsprings"):
        call scene_mia_ch1_hotsprings from _mod_call_mia_hs

    if _mod_is_ru():
        menu:
            "Снять полотенце":
                if renpy.has_label("scene_mia_ch1_back_view"):
                    call scene_mia_ch1_back_view from _mod_call_mia_bv_ru
                $ mia.affinity += 2
            "Оставить полотенце":
                $ mia.affinity += 1
    else:
        menu:
            "Remove your towel":
                if renpy.has_label("scene_mia_ch1_back_view"):
                    call scene_mia_ch1_back_view from _mod_call_mia_bv_en
                $ mia.affinity += 2
            "Keep your towel on":
                $ mia.affinity += 1

    $ day += 1
    $ chapter1p1_completed = True
    $ _mod_apply_cheats()
    jump mod_story_only_continue


label mod_story_only_continue:
    $ customer_mode = True
    $ _mod_apply_cheats()

    if renpy.has_label("balae_rank_2_event"):
        call balae_rank_2_event from _mod_call_bal_r2
    if renpy.has_label("tyra_rank_2_event"):
        call tyra_rank_2_event from _mod_call_tyr_r2
    if renpy.has_label("ashura_rank_2_event"):
        call ashura_rank_2_event from _mod_call_ash_r2
    if renpy.has_label("rat_rank_2_event"):
        call rat_rank_2_event from _mod_call_rat_r2
    if renpy.has_label("mia_rank_2_event"):
        call mia_rank_2_event from _mod_call_mia_r2
    if renpy.has_label("nicole_rank_2_event"):
        call nicole_rank_2_event from _mod_call_nic_r2

    $ _mod_apply_cheats()
    if renpy.has_label("chapter1pt2_start"):
        call chapter1pt2_start from _mod_call_ch1p2
    $ _mod_apply_cheats()
    if renpy.has_label("chapter1pt3_start"):
        call chapter1pt3_start from _mod_call_ch1p3
    $ _mod_apply_cheats()

    if renpy.has_label("ashura_rank_3_event"):
        call ashura_rank_3_event from _mod_call_ash_r3
    if renpy.has_label("balae_rank_3_event"):
        call balae_rank_3_event from _mod_call_bal_r3
    if renpy.has_label("nicole_rank_3_event"):
        call nicole_rank_3_event from _mod_call_nic_r3
    if renpy.has_label("rat_rank_3_event"):
        call rat_rank_3_event from _mod_call_rat_r3
    if renpy.has_label("tyra_rank_3_event"):
        call tyra_rank_3_event from _mod_call_tyr_r3
    if renpy.has_label("mia_rank_3_event"):
        call mia_rank_3_event from _mod_call_mia_r3

    $ _mod_apply_cheats()
    if renpy.has_label("chapter2pt1_start"):
        call chapter2pt1_start from _mod_call_ch2p1
    $ _mod_apply_cheats()
    if renpy.has_label("chapter2pt2_start"):
        call chapter2pt2_start from _mod_call_ch2p2
    $ _mod_apply_cheats()
    if renpy.has_label("chapter2pt3_start"):
        call chapter2pt3_start from _mod_call_ch2p3
    $ _mod_apply_cheats()

    jump mod_extra_events_menu


label mod_extra_events_menu:
    $ _mod_apply_cheats()
    scene bg wisp_realm
    with diss
    if _mod_is_ru():
        menu:
            "Смотреть доп. события (Nero, Mitsu, Aqua)":
                jump mod_play_extra_events
            "Открыть галерею (все арты и сцены)":
                jump mod_open_gallery_menu
            "Перейти к финалу сюжетного режима":
                if renpy.has_label("wisp_customer_mode_outro"):
                    call wisp_customer_mode_outro from _mod_call_outro_ru
                return
    else:
        menu:
            "Play Extra Character Events (Nero, Mitsu, Aqua)":
                jump mod_play_extra_events
            "Open Gallery (all images & scenes)":
                jump mod_open_gallery_menu
            "Finish Story Mode":
                if renpy.has_label("wisp_customer_mode_outro"):
                    call wisp_customer_mode_outro from _mod_call_outro_en
                return


label mod_play_extra_events:
    if renpy.has_label("nero_rank_2_event"):
        call nero_rank_2_event from _mod_call_nero_r2
    if renpy.has_label("nero_rank_3_event"):
        call nero_rank_3_event from _mod_call_nero_r3
    if renpy.has_label("mitsu_rank_5_event"):
        call mitsu_rank_5_event from _mod_call_mitsu_r5
    if renpy.has_label("mitsu_rank_10_event"):
        call mitsu_rank_10_event from _mod_call_mitsu_r10
    if renpy.has_label("mitsu_rank_15_event"):
        call mitsu_rank_15_event from _mod_call_mitsu_r15
    if renpy.has_label("aqua_phase_1_event"):
        call aqua_phase_1_event from _mod_call_aqua_p1
    if renpy.has_label("aqua_phase_2_event"):
        call aqua_phase_2_event from _mod_call_aqua_p2
    jump mod_open_gallery_menu
