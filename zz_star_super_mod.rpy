default persistent.mod_sp_cam_mode = "smooth"
default persistent.mod_sp_particles = True

init 999 python:
    _MOD_SP_CASH = 999999999
    _MOD_SP_SKILL = 100
    _MOD_SP_AFFECTION = 100
    _MOD_SP_LAST_CAM_STATE = None

    # Route New Game ("Start") through our mod start menu
    config.label_overrides["start"] = "mod_sp_start_router"

    _MOD_SP_MODAL_SCREENS = (
        "Gallery", "Contacts", "Codex", "Skills", "Inventory",
        "container_exchange", "preferences", "save", "load",
        "history", "about", "credits", "help", "changelog_list",
        "patrons", "confirm", "mod_sp_panel",
    )

    def _mod_sp_is_modal_open():
        if getattr(store, "main_menu", False):
            return True
        for _sc in _MOD_SP_MODAL_SCREENS:
            try:
                if renpy.get_screen(_sc):
                    return True
            except Exception:
                pass
        return False

    def _mod_sp_is_map_open():
        try:
            return bool(getattr(store, "CurrentLocID", ""))
        except Exception:
            return False

    def _mod_sp_apply_camera():
        global _MOD_SP_LAST_CAM_STATE
        try:
            # Never fight map clickables (loc_clickables) or HUD blur (master_blur)
            if _mod_sp_is_modal_open() or _mod_sp_is_map_open():
                _MOD_SP_LAST_CAM_STATE = "paused"
                return
            mode = getattr(persistent, "mod_sp_cam_mode", "smooth") or "smooth"
            if mode == _MOD_SP_LAST_CAM_STATE:
                return
            if mode == "smooth":
                renpy.show_layer_at(mod_sp_cam_smooth, layer="master", reset=False)
            elif mode == "dynamic":
                renpy.show_layer_at(mod_sp_cam_dynamic, layer="master", reset=False)
            else:
                renpy.show_layer_at(mod_sp_cam_reset, layer="master", reset=False)
            _MOD_SP_LAST_CAM_STATE = mode
        except Exception:
            pass

    def _mod_sp_set_cam_mode(mode):
        global _MOD_SP_LAST_CAM_STATE
        persistent.mod_sp_cam_mode = mode
        _MOD_SP_LAST_CAM_STATE = None
        try:
            if mode == "smooth":
                renpy.show_layer_at(mod_sp_cam_smooth, layer="master", reset=False)
            elif mode == "dynamic":
                renpy.show_layer_at(mod_sp_cam_dynamic, layer="master", reset=False)
            else:
                renpy.show_layer_at(mod_sp_cam_reset, layer="master", reset=False)
            renpy.save_persistent()
        except Exception:
            pass

    def _mod_sp_toggle_particles():
        persistent.mod_sp_particles = not bool(getattr(persistent, "mod_sp_particles", True))
        try:
            renpy.save_persistent()
        except Exception:
            pass

    def _mod_sp_fx_shake():
        try:
            renpy.play("audio/ui/btn_click.mp3", channel="sound")
            renpy.with_statement(hpunch)
        except Exception:
            pass

    def _mod_sp_fx_flash():
        try:
            renpy.play("audio/ui/btn_click.mp3", channel="sound")
            renpy.with_statement(Fade(0.15, 0.0, 0.45, color="#ffffff"))
        except Exception:
            pass

    def _mod_sp_play_ambience(path):
        try:
            if not path:
                renpy.music.stop(channel="music", fadeout=0.6)
            else:
                renpy.music.play(path, channel="music", loop=True, fadein=0.8, fadeout=0.4)
                renpy.music.set_volume(0.55, delay=0.3, channel="music")
        except Exception:
            pass

    # Keep every gallery scene permanently unlocked (and with max skills in replays)
    def IsSceneUnlocked(CatID, SceneID):
        return True

    def _mod_sp_unlock_persistent():
        try:
            # Gallery (all categories & scenes)
            gal = getattr(store, "lib_gallery", {})
            if not hasattr(persistent, "UnlockedGalleryScenes") or not isinstance(persistent.UnlockedGalleryScenes, dict):
                persistent.UnlockedGalleryScenes = {}
            skill_snap = {}
            for sid in getattr(store, "lib_skills", {}):
                skill_snap[sid] = _MOD_SP_SKILL
            for cat_id, cat_data in gal.items():
                scenes = cat_data.get("scenes", {}) if isinstance(cat_data, dict) else {}
                cat_entry = persistent.UnlockedGalleryScenes.setdefault(cat_id, {})
                sc_map = cat_entry.setdefault("scenes", {})
                for sc_id in scenes:
                    sc_entry = sc_map.setdefault(sc_id, {})
                    sc_entry["stored_player_name"] = getattr(store, "player_name", None) or getattr(store, "player_name_default", "MC")
                    sc_entry["stored_player_skills"] = dict(skill_snap)

            # Codex entries
            codex_reg = getattr(store, "lib_codex_entries", {})
            if isinstance(codex_reg, dict):
                uc = getattr(persistent, "UnlockedCodexEntryIDs", None)
                if not isinstance(uc, list):
                    uc = list(uc) if isinstance(uc, (set, tuple)) else []
                    persistent.UnlockedCodexEntryIDs = uc
                for cid in codex_reg:
                    if cid not in uc:
                        uc.append(cid)

            # Contacts
            contacts_reg = getattr(store, "lib_contacts", {})
            if isinstance(contacts_reg, dict):
                uco = getattr(persistent, "UnlockedContactIDs", None)
                if not isinstance(uco, set):
                    uco = set(uco) if isinstance(uco, (list, tuple)) else set()
                    persistent.UnlockedContactIDs = uco
                uco.update(contacts_reg.keys())

            renpy.save_persistent()
        except Exception:
            pass

    def _mod_sp_apply_all(notify=False):
        try:
            # 1. Ensure containers, worn items, skills & affection dicts exist
            if not hasattr(store, "Containers") or not isinstance(store.Containers, dict):
                store.Containers = {}
            if "player_inv" not in store.Containers or not isinstance(store.Containers["player_inv"], dict):
                store.Containers["player_inv"] = {}
            if not hasattr(store, "PlayerInventory_WornItems") or not isinstance(store.PlayerInventory_WornItems, list):
                store.PlayerInventory_WornItems = ["clothed", None]
            elif store.PlayerInventory_WornItems[0] is None and store.PlayerInventory_WornItems[1] is None:
                store.PlayerInventory_WornItems[0] = "clothed"

            # 2. Cash & zero debt
            if int(getattr(store, "PlayerInventory_Cash", 0) or 0) < 500000000:
                store.PlayerInventory_Cash = _MOD_SP_CASH
            store.player_debt = 0

            # 3. All 42 items in player inventory
            items_reg = getattr(store, "lib_items", {})
            inv = store.Containers["player_inv"]
            if isinstance(items_reg, dict):
                for item_id, item_def in items_reg.items():
                    if item_id == "clothed" and "clothed" in store.PlayerInventory_WornItems:
                        continue
                    is_wear = isinstance(item_def, dict) and ("wearable" in item_def)
                    target_qty = 1 if is_wear else 5
                    if int(inv.get(item_id, 0) or 0) < target_qty:
                        inv[item_id] = target_qty

            # 4. Initialize shops if missing
            shops_reg = getattr(store, "lib_shops", {})
            if isinstance(shops_reg, dict) and callable(globals().get("ShopInit")):
                for shop_id in shops_reg:
                    if shop_id not in store.Containers:
                        try:
                            ShopInit(shop_id)
                        except Exception:
                            pass

            # 5. All skills = 100
            if not hasattr(store, "AllPlayerSkillValues") or not isinstance(store.AllPlayerSkillValues, dict):
                store.AllPlayerSkillValues = {}
            for sid in getattr(store, "lib_skills", {}):
                if int(store.AllPlayerSkillValues.get(sid, 0) or 0) < _MOD_SP_SKILL:
                    store.AllPlayerSkillValues[sid] = _MOD_SP_SKILL

            # 6. All perks unlocked
            if not hasattr(store, "AllPlayerUnlockedPerks") or not isinstance(store.AllPlayerUnlockedPerks, set):
                store.AllPlayerUnlockedPerks = set()
            perks_reg = getattr(store, "lib_perks", {})
            if isinstance(perks_reg, dict):
                store.AllPlayerUnlockedPerks.update(perks_reg.keys())

            # 7. All affection levels = 100
            if not hasattr(store, "AffectionLevels") or not isinstance(store.AffectionLevels, dict):
                store.AffectionLevels = {}
            for cid in getattr(store, "AffectionableChars", {}):
                if int(store.AffectionLevels.get(cid, 0) or 0) < _MOD_SP_AFFECTION:
                    store.AffectionLevels[cid] = _MOD_SP_AFFECTION

            # 8. Open Mines map hint by default so player is never stuck
            store.hruv_seen = True

            # 9. Persistent gallery, codex & contacts
            _mod_sp_unlock_persistent()

            if notify and callable(globals().get("AddNotif")):
                AddNotif("MOD: 999M UC, все 42 предмета, навыки 100, перки, симпатии, галерея!")
                renpy.play("audio/sfx/triplebeep.mp3", channel="sound")
        except Exception:
            pass

    def _mod_sp_base_game_init():
        try:
            store.SaveGameWasNeverUpdated = False
            if callable(globals().get("ContainerCreate")) and "player_inv" not in getattr(store, "Containers", {}):
                ContainerCreate("player_inv")
            if store.PlayerInventory_WornItems[0] is None:
                store.PlayerInventory_WornItems[0] = "clothed"
            store.PlayerInventory_InvEyeState = 0
            if callable(globals().get("BuildPlayerSkillValues")):
                BuildPlayerSkillValues()
            if callable(globals().get("BuildAffectionCharList")):
                BuildAffectionCharList()
            if callable(globals().get("NotifHardClear")):
                NotifHardClear()
        except Exception:
            pass

    def _mod_sp_teleport(target_label):
        try:
            global _MOD_SP_LAST_CAM_STATE
            _MOD_SP_LAST_CAM_STATE = None
            store.CurrentLocID = ""
            renpy.play("audio/sfx/navcomp.mp3", channel="sound")
            renpy.hide_screen("mod_sp_panel")
            renpy.hide_screen("loc_screen")
            renpy.hide_screen("loc_look_around")
            _mod_sp_apply_all(notify=False)
            if renpy.has_label(target_label):
                renpy.jump(target_label)
        except Exception:
            pass

    # Hook day tick so cash/items/stats stay topped up each day
    _mod_sp_orig_add_day = globals().get("AddGameDay")
    if callable(_mod_sp_orig_add_day):
        def AddGameDay(Value=1):
            _rv = _mod_sp_orig_add_day(Value)
            _mod_sp_apply_all(notify=False)
            return _rv

    # Unlock gallery/codex/contacts immediately on boot (even from Main Menu)
    _mod_sp_unlock_persistent()

    if _mod_sp_apply_all not in config.start_callbacks:
        config.start_callbacks.append(_mod_sp_apply_all)
    if _mod_sp_apply_all not in config.after_load_callbacks:
        config.after_load_callbacks.append(_mod_sp_apply_all)
    if _mod_sp_apply_camera not in config.interact_callbacks:
        config.interact_callbacks.append(_mod_sp_apply_camera)

    for _scr in ("mod_sp_particles_overlay", "mod_sp_fab"):
        if _scr not in config.overlay_screens:
            config.overlay_screens.append(_scr)


# ============================================================
#  Camera & Atmospheric Particle Transforms (ATL, subpixel)
# ============================================================

transform mod_sp_cam_reset:
    subpixel True
    ease 0.5 zoom 1.0 xalign 0.5 yalign 0.5 xoffset 0 yoffset 0 rotate 0.0

transform mod_sp_cam_smooth:
    subpixel True
    anchor (0.5, 0.5)
    pos (0.5, 0.5)
    parallel:
        ease 5.5 zoom 1.04
        ease 5.5 zoom 1.01
        repeat
    parallel:
        ease 7.5 xoffset 14 yoffset -6
        ease 7.5 xoffset -14 yoffset 6
        repeat

transform mod_sp_cam_dynamic:
    subpixel True
    anchor (0.5, 0.5)
    pos (0.5, 0.5)
    parallel:
        ease 2.6 zoom 1.07
        ease 2.6 zoom 1.02
        repeat
    parallel:
        ease 3.4 xoffset 22 yoffset -10 rotate 0.35
        ease 3.4 xoffset -22 yoffset 10 rotate -0.35
        repeat

image mod_sp_mote_blue = Transform(Solid("#cfe7ff"), xysize=(4, 4), alpha=0.22)
image mod_sp_mote_violet = Transform(Solid("#c9a8ff"), xysize=(3, 3), alpha=0.18)
image mod_sp_mote_warm = Transform(Solid("#ffe6b8"), xysize=(2, 2), alpha=0.20)

screen mod_sp_particles_overlay():
    zorder -40
    if persistent.mod_sp_particles and not main_menu and not _mod_sp_is_modal_open():
        add SnowBlossom("mod_sp_mote_blue", count=18, border=40, xspeed=(-18, 18), yspeed=(-28, -10), start=0.0, fast=True)
        add SnowBlossom("mod_sp_mote_violet", count=12, border=40, xspeed=(-14, 22), yspeed=(-20, -6), start=0.0, fast=True)
        add SnowBlossom("mod_sp_mote_warm", count=10, border=40, xspeed=(-10, 12), yspeed=(-16, -5), start=0.0, fast=True)


# ============================================================
#  Floating MOD Button & Control Panel
# ============================================================

screen mod_sp_fab():
    zorder 120
    if not main_menu and not _mod_sp_is_modal_open():
        textbutton "MOD":
            align (0.988, 0.022)
            background Frame(Solid("#141a2ecc"), 0, 0)
            hover_background Frame(Solid("#2e3f6ee6"), 0, 0)
            padding (18, 8)
            text_font "fonts/Roboto-Bold.ttf"
            text_size 22
            text_color "#9ee7ff"
            text_hover_color "#ffffff"
            hover_sound "audio/ui/btn_hover.mp3"
            activate_sound "audio/ui/btn_click.mp3"
            action Show("mod_sp_panel")

screen mod_sp_panel():
    modal True
    zorder 220

    button:
        xfill True
        yfill True
        background Solid("#00000088")
        action Hide("mod_sp_panel")

    frame:
        align (0.5, 0.5)
        xsize 980
        padding (28, 24)
        background Solid("#0e1424f0")
        has vbox
        spacing 14

        hbox:
            xfill True
            text "SUPER MOD — Звёздная периферия 7.7":
                font "fonts/Roboto-Bold.ttf"
                size 28
                color "#9ee7ff"
                yalign 0.5
            null xfill True
            textbutton "X":
                text_font "fonts/Roboto-Bold.ttf"
                text_size 24
                text_color "#ff8080"
                hover_sound "audio/ui/btn_hover.mp3"
                activate_sound "audio/ui/btn_return.mp3"
                action Hide("mod_sp_panel")

        # Section 1: Camera & Visual FX
        text "Анимация сцены и эффекты:" font "fonts/Roboto-Bold.ttf" size 20 color "#e6ecff"
        hbox:
            spacing 10
            textbutton "Камера: ВЫКЛ":
                style "mod_sp_btn"
                selected (persistent.mod_sp_cam_mode == "off")
                action Function(_mod_sp_set_cam_mode, "off")
            textbutton "Камера: Плавная":
                style "mod_sp_btn"
                selected (persistent.mod_sp_cam_mode == "smooth")
                action Function(_mod_sp_set_cam_mode, "smooth")
            textbutton "Камера: Динамичная":
                style "mod_sp_btn"
                selected (persistent.mod_sp_cam_mode == "dynamic")
                action Function(_mod_sp_set_cam_mode, "dynamic")
            textbutton ("Частицы: ВКЛ" if persistent.mod_sp_particles else "Частицы: ВЫКЛ"):
                style "mod_sp_btn"
                selected persistent.mod_sp_particles
                action Function(_mod_sp_toggle_particles)

        hbox:
            spacing 10
            textbutton "Эффект: Тряска":
                style "mod_sp_btn"
                action Function(_mod_sp_fx_shake)
            textbutton "Эффект: Вспышка":
                style "mod_sp_btn"
                action Function(_mod_sp_fx_flash)

        # Section 2: Built-in Ambient Audio
        text "Фоновый звук / музыка (из самой игры):" font "fonts/Roboto-Bold.ttf" size 20 color "#e6ecff"
        hbox:
            spacing 10
            textbutton "Гул станции":
                style "mod_sp_btn"
                action Function(_mod_sp_play_ambience, "audio/ambience/hum.mp3")
            textbutton "Космопорт":
                style "mod_sp_btn"
                action Function(_mod_sp_play_ambience, "audio/ambience/spaceport_sound.mp3")
            textbutton "Ночной полёт":
                style "mod_sp_btn"
                action Function(_mod_sp_play_ambience, "audio/music/nightflying.mp3")
            textbutton "Спокойный фон":
                style "mod_sp_btn"
                action Function(_mod_sp_play_ambience, "audio/music/chill.ogg")
            textbutton "Стоп":
                style "mod_sp_btn"
                action Function(_mod_sp_play_ambience, None)

        # Section 3: Quick Story & Map Teleport
        text "Быстрый переход по сюжету и локациям:" font "fonts/Roboto-Bold.ttf" size 20 color "#e6ecff"
        grid 3 3:
            spacing 10
            xfill True
            textbutton "Карта PS-10":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "loc_ps10_map")
            textbutton "Бар Джинни":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "loc_ginny_bar_main")
            textbutton "Заброш. корабль":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "derelict1start")
            textbutton "Космопорт":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "ps10_spaceport")
            textbutton "Despina (Вход)":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "ps10_despina")
            textbutton "Отбор Despina":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "mss_selection")
            textbutton "Шахты PS-10":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "ps10_mines")
            textbutton "Рынок":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "ps10_market")
            textbutton "Purple Den":
                style "mod_sp_btn"
                xfill True
                action Function(_mod_sp_teleport, "ps10_pden")

        # Section 4: Cheats & Gallery
        hbox:
            spacing 10
            xfill True
            textbutton "Выдать всё (42 предмета, 999M UC, навыки 100)":
                style "mod_sp_btn_accent"
                action [Function(_mod_sp_apply_all, True)]
            null xfill True
            textbutton "Галерея (66 сцен)":
                style "mod_sp_btn"
                action [Hide("mod_sp_panel"), ShowMenu("Gallery")]

style mod_sp_btn is button:
    background Solid("#1d2846dd")
    hover_background Solid("#334a82ee")
    selected_background Solid("#2a6f97ee")
    padding (16, 10)
    hover_sound "audio/ui/btn_hover.mp3"
    activate_sound "audio/ui/btn_click.mp3"

style mod_sp_btn_text is button_text:
    font "fonts/Roboto-Regular.ttf"
    size 18
    color "#e8eeff"
    hover_color "#ffffff"
    selected_color "#ffffff"
    xalign 0.5

style mod_sp_btn_accent is mod_sp_btn:
    background Solid("#1b5e4edd")
    hover_background Solid("#278570ee")

style mod_sp_btn_accent_text is mod_sp_btn_text:
    font "fonts/Roboto-Bold.ttf"
    color "#d8fff3"


# ============================================================
#  Smart Story Start Router (replaces Start jump)
# ============================================================

label mod_sp_start_router:
    $ _mod_sp_base_game_init()
    $ _mod_sp_apply_all(notify=False)
    scene ps10_map with dissolve
    $ _mod_sp_play_ambience("audio/ambience/hum.mp3")
    call screen mod_sp_start_screen
    return

screen mod_sp_start_screen():
    modal True
    zorder 150
    frame:
        align (0.5, 0.5)
        xsize 980
        padding (32, 28)
        background Solid("#0b1120eb")
        has vbox
        spacing 12

        text "ЗВЁЗДНАЯ ПЕРИФЕРИЯ 7.7 — SUPER MOD":
            font "fonts/Roboto-Bold.ttf"
            size 30
            color "#9ee7ff"
            xalign 0.5

        text "Все 42 предмета • 999M UC • Навыки 100 • Все перки и симпатии • 66 сцен галереи • Анимация камеры и частиц":
            font "fonts/Roboto-Regular.ttf"
            size 18
            color "#bfd0f0"
            xalign 0.5
            text_align 0.5

        null height 6

        textbutton "1. После встречи в баре / капитан Jeanette → станция PS-10":
            style "mod_sp_btn_accent"
            xfill True
            action Jump("mod_sp_go_after_bar")

        textbutton "2. После заброшенного корабля / капитана → станция PS-10":
            style "mod_sp_btn"
            xfill True
            action Jump("mod_sp_go_after_derelict")

        textbutton "3. Начать квест заброшенного корабля (с капитаном)":
            style "mod_sp_btn"
            xfill True
            action Jump("mod_sp_go_derelict")

        textbutton "4. Космопорт / начало отбора на корабль Despina":
            style "mod_sp_btn"
            xfill True
            action Jump("mod_sp_go_starport")

        textbutton "5. Финал отбора на Despina (все 4 офицера пройдены)":
            style "mod_sp_btn"
            xfill True
            action Jump("mod_sp_go_selection")

        textbutton "6. С самого начала (Пролог со всеми читами и анимациями)":
            style "mod_sp_btn"
            xfill True
            action Jump("mod_sp_go_prologue")

        textbutton "7. Открыть галерею (все 66 сцен)":
            style "mod_sp_btn"
            xfill True
            action Show("Gallery")

label mod_sp_go_after_bar:
    $ game_day = 2
    $ ginnybj = True
    $ hruv_seen = True
    $ _mod_sp_apply_all(notify=True)
    jump loc_ps10_map

label mod_sp_go_after_derelict:
    $ game_day = 2
    $ ginnybj = True
    $ derelict1done = True
    $ scavcreds = True
    $ scavgun = True
    $ scavbottle = True
    $ scavcard = True
    $ hruv_seen = True
    $ _mod_sp_apply_all(notify=True)
    jump loc_ps10_map

label mod_sp_go_derelict:
    $ game_day = 2
    $ hruv_seen = True
    $ _mod_sp_apply_all(notify=True)
    jump derelict1start

label mod_sp_go_starport:
    $ game_day = 2
    $ hruv_seen = True
    $ _mod_sp_apply_all(notify=True)
    jump starport1

label mod_sp_go_selection:
    $ game_day = 5
    $ starportday1_seen = True
    $ amiraday1fin = True
    $ amiraday2fin = True
    $ amiraday3fin = True
    $ irisday1fin = True
    $ irisday2fin = True
    $ irisday3fin = True
    $ liseday1fin = True
    $ liseday2fin = True
    $ liseday3fin = True
    $ tessaday1fin = True
    $ tessaday2fin = True
    $ tessaday3fin = True
    $ _mod_sp_apply_all(notify=True)
    jump mss_selection

label mod_sp_go_prologue:
    $ _mod_sp_apply_all(notify=True)
    jump script_start
