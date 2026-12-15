# Function checklist

Generated from `ledger.json` by `tools/make_checklist.py`; update through `tools/mark.py`, never by hand.
`[x]` means **done: status understood or later and the contract is complete** (every required field filled, Subsystems doc and Checklist boxes ticked; rules in `tools/docs_gate.py`). A function without documentation stays `[ ]` whatever its status. Status ladder: untouched < decompiled < understood < ported < emu-compared < original-compared; pure Windows glue is `replaced`.

## Overall (356 functions)

| Stage | Count | Share |
|---|---|---|
| decompiled or later (status only) | 356 | 100% |
| understood or later (status only) | 356 | 100% |
| ported or later (status only) | 235 | 66% |
| emu-compared or later (status only) | 170 | 47% |
| original-compared or later (status only) | 169 | 47% |
| replaced by a ScummVM service | 169 | |
| **done (status understood or later and documented)** | **356** | **100%** |
| status ahead of its documentation | 0 | |

## By cluster

### 32-bit bitmap helpers (10/10 done)

- [x] `10b8:0024` inferred_blit_rows_keyed · depth 0 · 165 bytes · **replaced** — ENGINE: replaced: Blit rows with key colour 0 and span blits: engine builds a transparency map from key 0 (Nov reading)
- [x] `10b8:0104` inferred_blit_spans_keyed · depth 0 · 242 bytes · **replaced** — ENGINE: replaced: Blit rows with key colour 0 and span blits: engine builds a transparency map from key 0 (Nov reading)
- [x] `10b8:0254` inferred_blit_rows_copy · depth 0 · 130 bytes · **replaced** — ENGINE: replaced: Blit rows with key colour 0 and span blits: engine builds a transparency map from key 0 (Nov reading)
- [x] `10b8:02b2` inferred_blit_rows_prefixed · depth 0 · 146 bytes · **replaced** — ENGINE: replaced: Blit rows with key colour 0 and span blits: engine builds a transparency map from key 0 (Nov reading)
- [x] `10c8:0073` inferred_scale_ratio_class · depth 0 · 139 bytes · **understood** — ENGINE: unknown P042: Scale ratio class
- [x] `10c8:00fe` inferred_stretch_fail · depth 0 · 2 bytes · **replaced** — ENGINE: replaced P042: StretchDIB library entry and set-up: replaced by the engine's own scaling; resampling method is P042
- [x] `10c8:054e` inferred_fixed_mul · depth 0 · 73 bytes · **replaced** — ENGINE: replaced: Fixed point multiply and divide: the engine uses ScummVM frac_t
- [x] `10c8:059a` inferred_fixed_div · depth 0 · 76 bytes · **replaced** — ENGINE: replaced: Fixed point multiply and divide: the engine uses ScummVM frac_t
- [x] `10c8:0040` inferred_stretch_entry · depth 1 · 87 bytes · **replaced** — ENGINE: replaced P042: StretchDIB library entry and set-up: replaced by the engine's own scaling; resampling method is P042
- [x] `10c8:0100` inferred_stretch_setup · depth 1 · 291 bytes · **replaced** — ENGINE: replaced P042: StretchDIB library entry and set-up: replaced by the engine's own scaling; resampling method is P042

### audio and video (MCI, WaveMix) (23/23 done)

- [x] `10a8:0246` inferred_is_cached_sound · depth 6 · 69 bytes · **understood** — ENGINE: missing P032: Sound cache (SE effects, up to 20)
- [x] `10a8:028e` inferred_find_cached_sound · depth 6 · 82 bytes · **understood** — ENGINE: missing P032: Sound cache (SE effects, up to 20)
- [x] `10a8:02e2` inferred_cache_sound · depth 6 · 110 bytes · **understood** — ENGINE: missing P032: Sound cache (SE effects, up to 20)
- [x] `10a8:09f4` inferred_speech_queue_busy · depth 6 · 42 bytes · **ported** → `talk.cpp::TalkManager::talk/updateStatus` — ENGINE: differs P031: Speech queue of 20 lines, tracking variable, subtitle hold
- [x] `10a8:0c72` inferred_speech_deadline · depth 6 · 165 bytes · **ported** → `talk.cpp::TalkManager::talk/updateStatus` — ENGINE: differs P031: Speech queue of 20 lines, tracking variable, subtitle hold
- [x] `10a8:0d1a` inferred_string_copy · depth 6 · 67 bytes · **understood** — ENGINE: notneeded: String copy helper
- [x] `10a8:0000` inferred_mixer_activate · depth 7 · 66 bytes · **replaced** — ENGINE: replaced: WaveMix activate and init
- [x] `10a8:01e8` inferred_clear_sound_cache · depth 7 · 93 bytes · **understood** — ENGINE: missing P032: Sound cache (SE effects, up to 20)
- [x] `10a8:0350` inferred_free_sound_slot · depth 7 · 146 bytes · **understood** — ENGINE: missing P032: Sound cache (SE effects, up to 20)
- [x] `10a8:0980` inferred_clear_speech_queue · depth 7 · 116 bytes · **ported** → `talk.cpp::TalkManager::talk/updateStatus` — ENGINE: differs P031: Speech queue of 20 lines, tracking variable, subtitle hold
- [x] `10a8:00e2` inferred_init_mixer · depth 8 · 122 bytes · **replaced** — ENGINE: replaced: WaveMix activate and init
- [x] `10a8:03e2` inferred_free_all_sounds · depth 8 · 100 bytes · **understood** — ENGINE: missing P032: Sound cache (SE effects, up to 20)
- [x] `10a8:0a1e` inferred_play_music · depth 8 · 352 bytes · **ported** → `music.cpp::Music::playMID` — ENGINE: matches: Nov reading: sndtrack/ name + gm/fm + .mid; same name twice does nothing; loops
- [x] `10a8:0b7e` inferred_stop_all_audio · depth 8 · 63 bytes · **understood** — ENGINE: unknown: Stop all audio
- [x] `10a8:0bbe` inferred_loop_music · depth 8 · 179 bytes · **ported** → `music.cpp::Music::playMID` — ENGINE: matches: Nov reading: sndtrack/ name + gm/fm + .mid; same name twice does nothing; loops
- [x] `10a8:0446` inferred_load_sound · depth 16 · 306 bytes · **ported** → `sound.cpp::Sound::playSound` — ENGINE: differs P032: Plain effect playback on 3 rotating channels; load sound
- [x] `10a8:015e` inferred_play_sound · depth 17 · 138 bytes · **ported** → `sound.cpp::Sound::playSound` — ENGINE: differs P032: Plain effect playback on 3 rotating channels; load sound
- [x] `10a8:07dc` inferred_pump_speech_queue · depth 18 · 419 bytes · **ported** → `talk.cpp::TalkManager::talk/updateStatus` — ENGINE: differs P031: Speech queue of 20 lines, tracking variable, subtitle hold
- [x] `10a8:0042` inferred_stop_speech_and_continue · depth 19 · 79 bytes · **understood** — ENGINE: unknown P031: Stop speech and continue; wave-done callback that advances the speech queue
- [x] `10a8:0092` inferred_stop_speech_and_continue_2 · depth 19 · 79 bytes · **understood** — ENGINE: unknown P031: Stop speech and continue; wave-done callback that advances the speech queue
- [x] `10a8:057a` inferred_on_wave_done · depth 19 · 190 bytes · **understood** — ENGINE: unknown P031: Stop speech and continue; wave-done callback that advances the speech queue
- [x] `10a8:0638` inferred_queue_speech · depth 19 · 193 bytes · **ported** → `talk.cpp::TalkManager::talk/updateStatus` — ENGINE: differs P031: Speech queue of 20 lines, tracking variable, subtitle hold
- [x] `10a8:06fa` inferred_queue_sound · depth 19 · 224 bytes · **ported** → `talk.cpp::TalkManager::talk/updateStatus` — ENGINE: differs P031: Speech queue of 20 lines, tracking variable, subtitle hold

### clicking (2/2 done)

- [x] `1058:01e0` inferred_run_object_action · depth 21 · 1853 bytes · **understood** — ENGINE: unknown P036,P034: Click handling: walk first rule, verb lists, special rooms
- [x] `1058:0922` inferred_hit_test_click · depth 22 · 408 bytes · **understood** — ENGINE: unknown P036: Click handling: walk first rule, verb lists, special rooms

### conversations (16/16 done)

- [x] `1068:1654` inferred_unread_conv_line · depth 6 · 61 bytes · **understood** — ENGINE: unknown P030: Token reader and text loading: value cleaning, first line of text resources, speaker parsing
- [x] `1068:0edc` inferred_eval_rpn · depth 7 · 334 bytes · **understood** — ENGINE: unknown P029: Postfix conditions and assigns compiled from the file and evaluated
- [x] `1068:15b8` inferred_run_conversation_dialog · depth 7 · 154 bytes · **replaced** — unread | ENGINE: replaced P028: Windows dialog that lists and picks choices: the engine draws its own conversation box; choice handling per P028
- [x] `1068:1692` inferred_next_conv_token · depth 7 · 839 bytes · **understood** — ENGINE: unknown P030: Token reader and text loading: value cleaning, first line of text resources, speaker parsing
- [x] `1068:2074` inferred_find_entry_by_name · depth 7 · 103 bytes · **ported** → `conversation.cpp::Conversation::goTo/parseNode` — ENGINE: matches: Nov reading: node lookup by name, unknown or exit target ends the conversation, first true goto wins, fallthrough rule
- [x] `1068:20dc` inferred_find_node · depth 7 · 103 bytes · **ported** → `conversation.cpp::Conversation::goTo/parseNode` — ENGINE: matches: Nov reading: node lookup by name, unknown or exit target ends the conversation, first true goto wins, fallthrough rule
- [x] `1068:0000` inferred_free_conversation_ui · depth 8 · 108 bytes · **understood** — ENGINE: notneeded: Frees conversation UI and data
- [x] `1068:1030` inferred_fill_dialog_list · depth 8 · 422 bytes · **replaced** — starting node and entry list: follows the first goto whose condition (eval_rpn) is true, fills the list box with the texts of entries whose flags & 5 == 1, follows the node's fallthrough while its visible-entry count is not above the fallthrough number (node +0x34); posts selection messages | ENGINE: replaced P028: Windows dialog that lists and picks choices: the engine draws its own conversation box; choice handling per P028
- [x] `1068:2144` inferred_resolve_conversation_names · depth 8 · 566 bytes · **ported** → `conversation.cpp::Conversation::goTo/parseNode` — second pass: every goto/hide/unhide/destroy record's name (+0x2e) is looked up (20dc nodes, 2074 entries) and the pointer stored at +0x2a/+0x2c; node fallthrough name (+0x20) resolved into +0x36/+0x38 | ENGINE: matches: Nov reading: node lookup by name, unknown or exit target ends the conversation, first true goto wins, fallthrough rule
- [x] `1068:1efe` inferred_parse_conv_condition · depth 10 · 357 bytes · **understood** — parses the (Variable) condition prefix of goto/destroy lines ('Expression without ,' error); unread | ENGINE: unknown P029: Postfix conditions and assigns compiled from the file and evaluated
- [x] `1068:1c6c` inferred_load_conv_text · depth 16 · 242 bytes · **understood** — ENGINE: unknown P030: Token reader and text loading: value cleaning, first line of text resources, speaker parsing
- [x] `1068:2418` inferred_parse_entry · depth 18 · 885 bytes · **understood** — reads a CONV file into a node tree: NODE starts a node, ENTRY allocates a 0x42-byte entry (name +0x2b, flag bits at +0x29: INITIAL = 1, PERSIST = 2), TEXT/MESSAGE/HIDE/UNHIDE/ASSIGN/DESTROY/GOTO lists allocated per entry; speaker variable names with Speaker; record layout not resolved | entry body: lists at entry +0x15 (goto), +0x19 (hide), +0x1d (unhide), +0x21 (destroy), +0x25 (assign), message chain (0x17-byte nodes) via 1b6e, text via 1c6c; next entry at +0x3f/+0x41; partly read | ENGINE: unknown P028: Entry and node parsers and the file loader: node graph agreed in November, entry flag bits differ (P028)
- [x] `1068:27a8` inferred_parse_node · depth 19 · 709 bytes · **understood** — second loader variant (INITIAL, PERSIST keywords); unread | node body: ENTRY allocates a 0x42-byte entry (name +0x2b, flags +0x29: INITIAL bit 0, PERSIST bit 1) and parses its lines with 2418; FALLTHROUGH n, Node -> node +0x34 number and +0x20 name; GOTO -> 0x46-byte records chained at +0x42/+0x44 whose condition is compiled by 1efe/1e12; ASSIGN list; partly read | ENGINE: unknown P028: Entry and node parsers and the file loader: node graph agreed in November, entry flag bits differ (P028)
- [x] `1068:11da` inferred_entry_selected · depth 20 · 987 bytes · **replaced** — ENGINE: replaced P028: Windows dialog that lists and picks choices: the engine draws its own conversation box; choice handling per P028
- [x] `1068:2a72` inferred_load_conversation_file · depth 20 · 750 bytes · **understood** — loads conversation CONVnnnn (number from characters 4-7 of the name, DS:3438) as text, allocates the 0x242-byte conversation record at DS:5cba and fills it: SPEAKER -> 237a, CONVERSATION name, DECLARE -> variable slot, NODE -> 0x3e-byte node (name +0xc) via 27a8; then 2144 resolves names, and the compiled form is cached per conversation number (DS:6116) by 31a6/30a6; partly read | ENGINE: unknown P028: Entry and node parsers and the file loader: node graph agreed in November, entry flag bits differ (P028)
- [x] `1068:006c` DIALOGPROC · depth 21 · 3637 bytes · **replaced** — the conversation window procedure (3.6 KB): list box of choices, speaker pictures, subtitles; entry selection (EntrySelected) unread | window procedure: WM_PAINT draws the 640x70 panel and the custom list (hover, up/down keys 0x26/0x28 and 0x68/0x62), WM_INITDIALOG builds the images, mouse/key select calls inferred_entry_selected then inferred_fill_dialog_list; ends the dialog (ENDDIALOG + free) when the next node is 0; drawing details unread | ENGINE: replaced P028: Windows dialog that lists and picks choices: the engine draws its own conversation box; choice handling per P028

### dialogs (12/12 done)

- [x] `1010:0000` inferred_init_file_dialog · depth 6 · 165 bytes · **understood** — ENGINE: notneeded: Windows file dialog, About box, test and debug dialogs, small helper
- [x] `1010:00a6` inferred_dir_of_path · depth 6 · 120 bytes · **understood** — ENGINE: notneeded: Windows file dialog, About box, test and debug dialogs, small helper
- [x] `1010:0336` inferred_open_play_settings · depth 6 · 89 bytes · **replaced** — ENGINE: replaced P039: New game, quit question and play settings dialog: ScummVM menu and options
- [x] `1010:08a2` ABOUT_DLG_PROC · depth 6 · 105 bytes · **understood** — ENGINE: notneeded: Windows file dialog, About box, test and debug dialogs, small helper
- [x] `1010:0938` inferred_testing_dialog_proc · depth 6 · 223 bytes · **understood** — ENGINE: notneeded: Windows file dialog, About box, test and debug dialogs, small helper
- [x] `1010:0b72` inferred_add_clamped_byte · depth 6 · 76 bytes · **understood** — ENGINE: notneeded: Windows file dialog, About box, test and debug dialogs, small helper
- [x] `1010:0794` inferred_show_buffer_message · depth 7 · 50 bytes · **understood** — ENGINE: notneeded: Windows file dialog, About box, test and debug dialogs, small helper
- [x] `1010:0a44` inferred_read_options · depth 7 · 156 bytes · **replaced** — ENGINE: replaced P039: DARKSEED.INI options: ScummVM options (SkipTrans has no counterpart)
- [x] `1010:0ae0` inferred_write_options · depth 7 · 145 bytes · **replaced** — ENGINE: replaced P039: DARKSEED.INI options: ScummVM options (SkipTrans has no counterpart)
- [x] `1010:0230` inferred_confirm_quit · depth 9 · 260 bytes · **replaced** — ENGINE: replaced P039: New game, quit question and play settings dialog: ScummVM menu and options
- [x] `1010:0390` PLAYSET_DLG_PROC · depth 9 · 965 bytes · **replaced** — ENGINE: replaced P039: New game, quit question and play settings dialog: ScummVM menu and options
- [x] `1010:011e` inferred_new_game · depth 20 · 272 bytes · **replaced** — ENGINE: replaced P039: New game, quit question and play settings dialog: ScummVM menu and options

### dialogs and options (7/7 done)

- [x] `1060:00fc` inferred_take_rest · depth 6 · 138 bytes · **understood** — ENGINE: unknown: Text tokenizing helpers (upper-case, identifier, rest of line, word, token): the engine reads script text through DATFile; edge cases (case folding, trimming) not compared
- [x] `1060:0378` inferred_add_variable · depth 6 · 274 bytes · **ported** → `variables.cpp::Variables::get/set` — ENGINE: differs P009: Sorted variable table with a dummy variable at index 0, signed 16-bit values; engine uses a hash map with 32-bit values
- [x] `1060:0554` inferred_remove_variable · depth 6 · 251 bytes · **ported** → `variables.cpp::Variables::addLocal/clearLocal` — ENGINE: differs P009: Room-local variables: 20 placeholder slots reset on unload; engine keeps a map
- [x] `1060:1182` inferred_fill_variable_combo · depth 6 · 93 bytes · **understood** — ENGINE: notneeded: Variable dump and the variable checker debug dialog
- [x] `1060:11e0` inferred_show_variable_values · depth 6 · 170 bytes · **understood** — ENGINE: notneeded: Variable dump and the variable checker debug dialog
- [x] `1060:0b62` inferred_dump_variables · depth 8 · 226 bytes · **understood** — ENGINE: notneeded: Variable dump and the variable checker debug dialog
- [x] `1060:128a` VAR_CHECKER_PROC · depth 8 · 399 bytes · **understood** — ENGINE: notneeded: Variable dump and the variable checker debug dialog

### dialogs and saves (7/7 done)

- [x] `1018:0566` inferred_open_save_dialog · depth 6 · 89 bytes · **replaced** — ENGINE: replaced P039: Load and save dialogs: ScummVM save/load
- [x] `1018:05c0` inferred_xor_scramble · depth 6 · 136 bytes · **understood** — ENGINE: missing P040: Original save format (XOR key) and loader: only needed to import original saves
- [x] `1018:0000` LOADGAMEPROC · depth 7 · 459 bytes · **replaced** — ENGINE: replaced P039: Load and save dialogs: ScummVM save/load
- [x] `1018:09ce` inferred_write_save_file · depth 8 · 630 bytes · **replaced** — ENGINE: replaced P039: Writing original-format saves: ScummVM saves instead
- [x] `1018:0278` SAVEGAMEPROC · depth 9 · 702 bytes · **replaced** — ENGINE: replaced P039: Load and save dialogs: ScummVM save/load
- [x] `1018:0648` inferred_load_save_file · depth 21 · 900 bytes · **understood** — ENGINE: missing P040: Original save format (XOR key) and loader: only needed to import original saves
- [x] `1018:01fa` inferred_open_load_dialog · depth 22 · 126 bytes · **replaced** — ENGINE: replaced P039: Load and save dialogs: ScummVM save/load

### dialogs and script (12/12 done)

- [x] `1068:19ea` inferred_append_trimmed · depth 6 · 138 bytes · **understood** — ENGINE: unknown P030: Token reader and text loading: value cleaning, first line of text resources, speaker parsing
- [x] `1068:1d60` inferred_operand_extent · depth 6 · 107 bytes · **understood** — ENGINE: unknown P029: Postfix conditions and assigns compiled from the file and evaluated
- [x] `1068:30a6` inferred_restore_entry_flags · depth 6 · 132 bytes · **replaced** — ENGINE: replaced P028,P039: Entry flag save/restore for the original save file: ScummVM save of the flags
- [x] `1068:312a` inferred_save_entry_flags · depth 6 · 124 bytes · **replaced** — ENGINE: replaced P028,P039: Entry flag save/restore for the original save file: ScummVM save of the flags
- [x] `1068:3280` inferred_fill_huge · depth 6 · 60 bytes · **replaced** — ENGINE: replaced: Huge-pointer fill helper
- [x] `1068:237a` inferred_parse_speaker · depth 7 · 158 bytes · **understood** — ENGINE: unknown P030: Token reader and text loading: value cleaning, first line of text resources, speaker parsing
- [x] `1068:2d64` inferred_free_conversation · depth 7 · 833 bytes · **understood** — ENGINE: notneeded: Frees conversation UI and data
- [x] `1068:1dcc` inferred_compile_operand · depth 8 · 69 bytes · **understood** — ENGINE: unknown P029: Postfix conditions and assigns compiled from the file and evaluated
- [x] `1068:31a6` inferred_snapshot_entry_flags · depth 8 · 218 bytes · **replaced** — ENGINE: replaced P028,P039: Entry flag save/restore for the original save file: ScummVM save of the flags
- [x] `1068:1e12` inferred_compile_condition · depth 9 · 234 bytes · **understood** — ENGINE: unknown P029: Postfix conditions and assigns compiled from the file and evaluated
- [x] `1068:1a74` inferred_load_message_text · depth 16 · 249 bytes · **understood** — ENGINE: unknown P030: Token reader and text loading: value cleaning, first line of text resources, speaker parsing
- [x] `1068:1b6e` inferred_parse_messages · depth 17 · 253 bytes · **understood** — ENGINE: unknown P030: Token reader and text loading: value cleaning, first line of text resources, speaker parsing

### game tick (6/6 done)

- [x] `1048:24ee` inferred_start_room_media · depth 11 · 1372 bytes · **ported** → `events.cpp::Events::roomGo/roomEnter` — AVI video start (OPEN avivideo, play vfw ...); unread | finds the entry record matching FromRoom and true condition; fixes palette (flag +0x14 bit 0), starts the AVI named in Anim= (names beginning with T/t play full screen 0,0,320,240) via MCI; MCI part unread | ENGINE: differs P033: Entering a room: entry choice, entry video, start position; skip rules for T / cut / abh videos missing
- [x] `1048:2b8e` inferred_enter_room · depth 18 · 1699 bytes · **ported** → `events.cpp::Events::roomGo/roomEnter` — builds GL00_%X%02d.000 from room/100 and room%100, loads that glue file, then OBJ file; partly read | builds GL00_%X%02d.000 and loads it, loads ROOM file via 1048:1f6e and OBJ file via 1048:093e, loads WALKMAP bitmap into a 80x48 grid at room+0x52 (8 border columns each side), loads per-frame images through 1070:0000, creates the sprite records; helpers 1078:03be/0106/00ca unread | ENGINE: differs P033: Entering a room: entry choice, entry video, start position; skip rules for T / cut / abh videos missing
- [x] `1048:3236` inferred_enter_room_and_start · depth 19 · 73 bytes · **ported** → `events.cpp::Events::roomGo/roomEnter` — SysMapBlock handling; unread | ENGINE: differs P033: Entering a room: entry choice, entry video, start position; skip rules for T / cut / abh videos missing
- [x] `1038:1ade` inferred_world_step · depth 20 · 2767 bytes · **ported** → `mike.cpp::Mike::updateStatus/advanceWalk` — called from the tick when DS:610e (room-changed flag) is set; unread | ENGINE: differs P021,P022,P016: World step: animations, player walk along the path, redraw
- [x] `1048:2a50` inferred_run_room_entry · depth 20 · 315 bytes · **ported** → `events.cpp::Events::roomGo/roomEnter` — exit/room-change variables (FromRoom, LastAction); unread | ENGINE: differs P033: Entering a room: entry choice, entry video, start position; skip rules for T / cut / abh videos missing
- [x] `1038:086e` inferred_game_tick · depth 21 · 4706 bytes · **ported** → `events.cpp::Events::mainLoop` — WM_TIMER handler called from WINPROC every timer tick with the window message words; the main per-tick update (animation frames, SEQUENCE=, SPEECH=, CHANGEAT=, AVI control, GoingOut, SysReadyExit); not read | partly read: see SUBSYSTEMS 'The game tick'; script and AVI parts unread | ENGINE: differs D-TIMING,P022: Timer tick: 1000 / DS:0046 ms; engine loop ticks every 10 ms of delay

### game variables (19/19 done)

- [x] `1060:0000` inferred_uppercase · depth 6 · 98 bytes · **understood** — ENGINE: unknown: Text tokenizing helpers (upper-case, identifier, rest of line, word, token): the engine reads script text through DATFile; edge cases (case folding, trimming) not compared
- [x] `1060:0062` inferred_next_identifier · depth 6 · 152 bytes · **understood** — ENGINE: unknown: Text tokenizing helpers (upper-case, identifier, rest of line, word, token): the engine reads script text through DATFile; edge cases (case folding, trimming) not compared
- [x] `1060:0188` inferred_next_word · depth 6 · 152 bytes · **understood** — ENGINE: unknown: Text tokenizing helpers (upper-case, identifier, rest of line, word, token): the engine reads script text through DATFile; edge cases (case folding, trimming) not compared
- [x] `1060:0222` inferred_next_token · depth 6 · 152 bytes · **understood** — ENGINE: unknown: Text tokenizing helpers (upper-case, identifier, rest of line, word, token): the engine reads script text through DATFile; edge cases (case folding, trimming) not compared
- [x] `1060:048e` inferred_register_local_var · depth 6 · 194 bytes · **ported** → `variables.cpp::Variables::addLocal/clearLocal` — ENGINE: differs P009: Room-local variables: 20 placeholder slots reset on unload; engine keeps a map
- [x] `1060:0846` inferred_test_terms · depth 6 · 210 bytes · **ported** → `variables.cpp::Variables::evalCondition/evalConditionPart` — ENGINE: differs P006,P007,P008,P009: Any list true, all terms in a list true; prefix meanings; empty list false; list cut at 10 terms
- [x] `1060:092e` inferred_apply_terms · depth 6 · 200 bytes · **ported** → `variables.cpp::Variables::evalChange/evalChangePart` — ENGINE: differs P007,P008,P009: Apply the terms of a list to the variables
- [x] `1060:0c44` inferred_parse_numbers · depth 6 · 232 bytes · **understood** — ENGINE: unknown: Number lists with the V(n) and V(n d) repeat and ramp forms: the engine has a helper of that kind, not compared in detail
- [x] `1060:0d2e` inferred_parse_number_list · depth 6 · 490 bytes · **understood** — ENGINE: unknown: Number lists with the V(n) and V(n d) repeat and ramp forms: the engine has a helper of that kind, not compared in detail
- [x] `1060:0f1c` inferred_parse_long_list · depth 6 · 290 bytes · **understood** — parses numbers into 32-bit values for POSX/POSY; the multiply step is garbled in the decompile | ENGINE: unknown: Number lists with the V(n) and V(n d) repeat and ramp forms: the engine has a helper of that kind, not compared in detail
- [x] `1060:02bc` inferred_find_var · depth 7 · 184 bytes · **ported** → `variables.cpp::Variables::get/set` — ENGINE: differs P009: Sorted variable table with a dummy variable at index 0, signed 16-bit values; engine uses a hash map with 32-bit values
- [x] `1060:07a8` inferred_free_term_list · depth 7 · 77 bytes · **ported** → `variables.cpp::Variables::evalCondition/evalChange` — ENGINE: differs P006,P007,P008,P009: Parses a list of terms (and frees it)
- [x] `1060:07f6` inferred_test_any · depth 7 · 78 bytes · **ported** → `variables.cpp::Variables::evalCondition/evalConditionPart` — ENGINE: differs P006,P007,P008,P009: Any list true, all terms in a list true; prefix meanings; empty list false; list cut at 10 terms
- [x] `1060:1040` inferred_read_idx_line · depth 7 · 121 bytes · **ported** → `variables.cpp::Variables::loadFromIDX` — ENGINE: differs P009: Reads GAMEVAR line by line into the sorted table; engine builds a map (same names and values)
- [x] `1060:0652` inferred_parse_terms · depth 8 · 337 bytes · **ported** → `variables.cpp::Variables::evalCondition/evalChange` — ENGINE: differs P006,P007,P008,P009: Parses a list of terms (and frees it)
- [x] `1060:0a0a` inferred_apply_terms_for_var · depth 8 · 226 bytes · **ported** → `variables.cpp::Variables::evalChange/evalChangePart` — ENGINE: differs P007,P008,P009: Apply the terms of a list to the variables
- [x] `1060:0b00` inferred_get_var · depth 8 · 37 bytes · **ported** → `variables.cpp::Variables::get/set` — ENGINE: differs P009: Sorted variable table with a dummy variable at index 0, signed 16-bit values; engine uses a hash map with 32-bit values
- [x] `1060:0b26` inferred_set_var · depth 8 · 58 bytes · **ported** → `variables.cpp::Variables::get/set` — ENGINE: differs P009: Sorted variable table with a dummy variable at index 0, signed 16-bit values; engine uses a hash map with 32-bit values
- [x] `1060:10ba` inferred_load_game_vars · depth 16 · 199 bytes · **ported** → `variables.cpp::Variables::loadFromIDX` — ENGINE: differs P009: Reads GAMEVAR line by line into the sorted table; engine builds a map (same names and values)

### graphics and bitmaps (2/2 done)

- [x] `1038:01a4` inferred_free_scroll_picture · depth 7 · 63 bytes · **understood** — ENGINE: missing P035: DS2RUN.HDR scroll picture for the credits (room 999)
- [x] `1038:0000` inferred_load_scroll_picture · depth 9 · 419 bytes · **understood** — ENGINE: missing P035: DS2RUN.HDR scroll picture for the credits (room 999)

### graphics and palette (26/26 done)

- [x] `1080:0000` inferred_copy_string · depth 6 · 67 bytes · **replaced** — ScummVM: Common::String
- [x] `1080:0044` inferred_append_string · depth 6 · 91 bytes · **replaced** — ScummVM: Common::String
- [x] `1080:00a0` inferred_vga6_to_8bit · depth 6 · 34 bytes · **understood** — ENGINE: unknown: 6-bit VGA component to 8 bits (value*255/63); check where the engine converts 6-bit palettes, if at all
- [x] `1080:00c2` inferred_delete_game_palette · depth 6 · 44 bytes · **replaced** — Windows resource cleanup
- [x] `1080:02f0` inferred_fade_to_black · depth 6 · 154 bytes · **understood** — ENGINE: missing P023: Fade to black
- [x] `1080:038a` inferred_dim_palette · depth 6 · 143 bytes · **understood** — ENGINE: missing P024: Dim and undim for pause
- [x] `1080:041a` inferred_undim_palette · depth 6 · 128 bytes · **understood** — ENGINE: missing P024: Dim and undim for pause
- [x] `1080:062a` inferred_delete_object_20d0 · depth 6 · 38 bytes · **replaced** — Windows resource cleanup
- [x] `1080:0920` inferred_unrealize_palette · depth 6 · 105 bytes · **replaced** — ScummVM: palette set directly
- [x] `1080:098a` inferred_realize_palette · depth 6 · 110 bytes · **replaced** — ScummVM: palette set directly
- [x] `1080:0ad6` inferred_read_image_header · depth 6 · 90 bytes · **ported** → `sprite.cpp::Sprite::loadFromBMP` — ENGINE: differs P015: Loads a BMP and keeps the placement header words; the engine reads them as clamped feet positions
- [x] `1080:0cc8` inferred_blit_bitmap_plain · depth 6 · 108 bytes · **replaced** — ENGINE: replaced: Windows bitmap creation and plain blit
- [x] `1080:0d34` inferred_random_below · depth 6 · 34 bytes · **replaced** — ENGINE: replaced: rand() % limit: ScummVM random source
- [x] `1080:06f8` inferred_free_block · depth 7 · 33 bytes · **replaced** — ENGINE: replaced: Free memory / image record
- [x] `1080:07a0` inferred_free_image · depth 7 · 95 bytes · **replaced** — ENGINE: replaced: Free memory / image record
- [x] `1080:0d56` inferred_draw_image_record · depth 7 · 148 bytes · **replaced** — ENGINE: replaced: Draw an image record with key colour 0, negative y forced to 0 (not clipped), negative x clipped later
- [x] `1080:00ee` inferred_set_windows_palette · depth 8 · 239 bytes · **replaced** — ENGINE: replaced: Windows logical palette from a .pal: the engine sets the ScummVM palette; entry order B, G, R matches loadFromPALRGBA
- [x] `1080:01de` inferred_cycle_palette · depth 8 · 274 bytes · **understood** — ENGINE: missing P025: Palette cycling
- [x] `1080:049a` inferred_make_bmp_palette · depth 8 · 400 bytes · **ported** → `palette.cpp::Palette::makeSystemCompatible` — ENGINE: differs P027: Entries 0 and 255 forced to black and white, 1..254 animatable, optional lightening
- [x] `1080:09f8` inferred_create_bitmap_from_image · depth 8 · 220 bytes · **replaced** — ENGINE: replaced: Windows bitmap creation and plain blit
- [x] `1080:0b30` inferred_create_bitmap_with_palette · depth 8 · 175 bytes · **replaced** — ENGINE: replaced: Windows bitmap creation and plain blit
- [x] `1080:0be0` inferred_make_bitmap_rgb · depth 8 · 231 bytes · **replaced** — ENGINE: replaced: Windows bitmap creation and plain blit
- [x] `1080:0650` inferred_load_palette_into_dc · depth 16 · 168 bytes · **replaced** — ENGINE: replaced: Windows logical palette from a .pal: the engine sets the ScummVM palette; entry order B, G, R matches loadFromPALRGBA
- [x] `1080:071a` inferred_load_palette_file · depth 16 · 133 bytes · **ported** → `palette.cpp::Palette::loadFromPALRGBA` — ENGINE: matches: Nov reading: 256 x (B, G, R, unused)
- [x] `1080:0800` inferred_load_mask · depth 16 · 143 bytes · **understood** — ENGINE: unknown: .BMM masks: not compared in November
- [x] `1080:0890` inferred_load_image · depth 16 · 143 bytes · **ported** → `sprite.cpp::Sprite::loadFromBMP` — ENGINE: differs P015: Loads a BMP and keeps the placement header words; the engine reads them as clamped feet positions

### graphics and sprites (26/26 done)

- [x] `1078:00ca` inferred_set_scene_clip · depth 6 · 60 bytes · **understood** — ENGINE: unknown P018: Scene clip, sprite init, rectangle buffer and scene lists: different compositor design in the engine
- [x] `1078:0106` inferred_init_sprite · depth 6 · 107 bytes · **understood** — ENGINE: unknown P018: Scene clip, sprite init, rectangle buffer and scene lists: different compositor design in the engine
- [x] `1078:043e` inferred_empty_function · depth 6 · 22 bytes · **understood** — ENGINE: notneeded: Debug text drawing and an empty function
- [x] `1078:05be` inferred_sort_sprite_list · depth 6 · 309 bytes · **understood** — ENGINE: unknown P018: Sort by anchor y (selection sort, not stable)
- [x] `1078:0806` inferred_remove_sprite · depth 6 · 184 bytes · **understood** — ENGINE: unknown P018: Add and remove sprites
- [x] `10b0:0000` inferred_draw_bitmap_clipped · depth 6 · 764 bytes · **replaced** — ENGINE: replaced: Clipped bitmap draw with key colour
- [x] `1070:0136` inferred_image_cache_release · depth 7 · 227 bytes · **understood** — ENGINE: notneeded: Image cache with use counts; memory behaviour only
- [x] `1078:0000` inferred_draw_debug_text · depth 7 · 202 bytes · **understood** — ENGINE: notneeded: Debug text drawing and an empty function
- [x] `1078:03be` inferred_init_scene_lists · depth 7 · 127 bytes · **understood** — ENGINE: unknown P018: Scene clip, sprite init, rectangle buffer and scene lists: different compositor design in the engine
- [x] `1078:08c0` inferred_add_sprite · depth 7 · 315 bytes · **understood** — ENGINE: unknown P018: Add and remove sprites
- [x] `1078:1aea` inferred_draw_image_to_buffer · depth 7 · 130 bytes · **replaced** — ENGINE: replaced: Draw an image into a buffer or rectangle
- [x] `1078:1b6c` inferred_draw_image_rect · depth 7 · 120 bytes · **replaced** — ENGINE: replaced: Draw an image into a buffer or rectangle
- [x] `1078:0172` inferred_begin_rect_buffer · depth 8 · 585 bytes · **understood** — ENGINE: unknown P018: Scene clip, sprite init, rectangle buffer and scene lists: different compositor design in the engine
- [x] `1078:0454` inferred_draw_sprite · depth 8 · 362 bytes · **understood** — ENGINE: unknown P018: Draw one sprite clipped to its own rectangle; draw both lists (list 1 always on top)
- [x] `1078:18d8` inferred_update_sprite · depth 8 · 528 bytes · **understood** — ENGINE: unknown P015,P018: Dirty-rectangle repaint: top-left = anchor + placement words (P015). Not needed as a mechanism, but order and clipping must match
- [x] `1078:06f4` inferred_draw_sprite_lists · depth 9 · 274 bytes · **understood** — ENGINE: unknown P018: Draw one sprite clipped to its own rectangle; draw both lists (list 1 always on top)
- [x] `1078:0a00` inferred_erase_sprite_rect · depth 10 · 398 bytes · **understood** — ENGINE: unknown P015,P018: Dirty-rectangle repaint: top-left = anchor + placement words (P015). Not needed as a mechanism, but order and clipping must match
- [x] `1078:0b8e` inferred_first_draw_sprite_rect · depth 10 · 465 bytes · **understood** — ENGINE: unknown P015,P018: Dirty-rectangle repaint: top-left = anchor + placement words (P015). Not needed as a mechanism, but order and clipping must match
- [x] `1078:1238` inferred_repaint_window_rect · depth 10 · 1370 bytes · **understood** — ENGINE: unknown P015,P018: Dirty-rectangle repaint: top-left = anchor + placement words (P015). Not needed as a mechanism, but order and clipping must match
- [x] `1078:1796` inferred_redraw_rect · depth 10 · 321 bytes · **understood** — compositor: redraws a dirty rect of the scene (background image, objects, StretchBlt); partly read | ENGINE: unknown P015,P018: Dirty-rectangle repaint: top-left = anchor + placement words (P015). Not needed as a mechanism, but order and clipping must match
- [x] `1078:0d60` inferred_update_sprite_now · depth 11 · 718 bytes · **understood** — ENGINE: unknown P015,P018: Dirty-rectangle repaint: top-left = anchor + placement words (P015). Not needed as a mechanism, but order and clipping must match
- [x] `1078:1030` inferred_update_sprite_in_rect · depth 11 · 518 bytes · **understood** — compositor: moves an object, redraws dirty rect (background, objects), StretchBlts to screen; sets object position = image offsets (a,b) + object anchor; partly read | ENGINE: unknown P015,P018: Dirty-rectangle repaint: top-left = anchor + placement words (P015). Not needed as a mechanism, but order and clipping must match
- [x] `10c0:0000` inferred_stretch_dib · depth 13 · 600 bytes · **replaced** — wrapper of the 'stretch.c' stretch library (asserts on null pointers and unequal bit depth, clips to the destination, calls 10c8:0040); the resampling in 10c8 is unread | ENGINE: replaced: StretchDIB
- [x] `1020:0656` inferred_scale_image · depth 14 · 953 bytes · **ported** → `sprite.cpp::Sprite::setScale; mike.cpp` — ENGINE: differs P016,P017,P042: Scale rule constants and placement offset rounding differ; pixel resampling method unchecked
- [x] `1038:01e4` inferred_update_room_sprites · depth 15 · 1671 bytes · **understood** — updates every room object's sprite and Mike's two sprites (scales images with 1020:0656, registers changes with 1078:18d8), then repaints with 1078:1796; partly read | ENGINE: unknown P018: Redraws the whole room each step; the engine redraws dirty rectangles per frame
- [x] `1070:0000` inferred_image_cache_get · depth 17 · 307 bytes · **understood** — ENGINE: notneeded: Image cache with use counts; memory behaviour only

### main window and input (22/22 done)

- [x] `1000:0000` inferred_set_rect · depth 6 · 51 bytes · **replaced** — ENGINE: replaced: C runtime / Common::Rect and string helpers
- [x] `1000:1016` POPUPPROC · depth 6 · 605 bytes · **replaced** — ENGINE: replaced P041: Windows message loop, timer and the popup button strip are replaced by ScummVM events and its menu; behaviour of single keys is P041
- [x] `1000:1a98` inferred_next_word · depth 6 · 115 bytes · **replaced** — ENGINE: replaced: C runtime / Common::Rect and string helpers
- [x] `1008:00b6` inferred_restore_cursor · depth 6 · 31 bytes · **understood** — ENGINE: unknown P036: Cursor choice over the inventory bar; engine behaviour not compared line by line
- [x] `1008:0f86` inferred_build_dim_remap · depth 6 · 309 bytes · **understood** — ENGINE: unknown P038: Dim backdrop colour remap table
- [x] `1000:1b0e` inferred_parse_command_line · depth 7 · 290 bytes · **replaced** — ENGINE: replaced: Command line options: ScummVM launcher
- [x] `1000:1d1a` inferred_toggle_music · depth 7 · 187 bytes · **ported** → `sound.cpp, music.cpp (mute through ScummVM options)` — ENGINE: differs P041: M and D keys toggle sound/music in the original; ScummVM volume options instead
- [x] `1000:1c36` inferred_toggle_digital_sound · depth 8 · 226 bytes · **ported** → `sound.cpp, music.cpp (mute through ScummVM options)` — ENGINE: differs P041: M and D keys toggle sound/music in the original; ScummVM volume options instead
- [x] `1008:00d6` inferred_draw_inventory_left_arrow · depth 8 · 224 bytes · **ported** → `inventorybox.cpp::InventoryBox::build/redraw` — ENGINE: differs P037: Bar layout: 10 items 50 apart from x = 70, arrow ends 80 wide; engine shows 9 items
- [x] `1008:01b8` inferred_draw_inventory_right_arrow · depth 8 · 232 bytes · **ported** → `inventorybox.cpp::InventoryBox::build/redraw` — ENGINE: differs P037: Bar layout: 10 items 50 apart from x = 70, arrow ends 80 wide; engine shows 9 items
- [x] `1008:02a2` inferred_draw_inventory_bar · depth 8 · 389 bytes · **ported** → `inventorybox.cpp::InventoryBox::build/redraw` — ENGINE: differs P037: Bar layout: 10 items 50 apart from x = 70, arrow ends 80 wide; engine shows 9 items
- [x] `1008:0a58` inferred_free_inventory_images · depth 8 · 158 bytes · **replaced** — ENGINE: replaced: Frees images; engine owns Sprites
- [x] `1008:0000` inferred_set_inventory_cursor_arrow · depth 9 · 75 bytes · **understood** — ENGINE: unknown P036: Cursor choice over the inventory bar; engine behaviour not compared line by line
- [x] `1008:004c` inferred_set_inventory_cursor_item · depth 9 · 104 bytes · **understood** — ENGINE: unknown P036: Cursor choice over the inventory bar; engine behaviour not compared line by line
- [x] `1008:0e16` inferred_demote_have_items · depth 9 · 182 bytes · **understood** — ENGINE: unknown P036: "Have..." variables promoted/demoted between 0, 1 and 2 when idle: check against Inventory::updateItems and the script variables
- [x] `1008:0ece` inferred_promote_have_items · depth 9 · 182 bytes · **understood** — ENGINE: unknown P036: "Have..." variables promoted/demoted between 0, 1 and 2 when idle: check against Inventory::updateItems and the script variables
- [x] `1000:19f2` inferred_show_centered_picture · depth 17 · 166 bytes · **understood** — ENGINE: unknown: Shows one picture centred on a black screen (splash/error screens?). Callers not read; settle by reading the callers
- [x] `1008:0af6` inferred_open_inventory_bar · depth 17 · 800 bytes · **ported** → `inventorybox.cpp::InventoryBox::build/redraw` — ENGINE: differs P037: Bar layout: 10 items 50 apart from x = 70, arrow ends 80 wide; engine shows 9 items
- [x] `1000:0034` inferred_win_main · depth 22 · 513 bytes · **replaced** — ENGINE: replaced P041: Windows message loop, timer and the popup button strip are replaced by ScummVM events and its menu; behaviour of single keys is P041
- [x] `1000:12be` inferred_handle_key · depth 23 · 1829 bytes · **ported** → `events.cpp::Events::handleInput` — ENGINE: differs P041: Pointer movement from the keyboard, function keys, M/D/P: not present (the engine uses F5 for the ScummVM menu)
- [x] `1000:0236` WINPROC · depth 24 · 3482 bytes · **replaced** — ENGINE: replaced P041: Windows message loop, timer and the popup button strip are replaced by ScummVM events and its menu; behaviour of single keys is P041
- [x] `1008:0428` DLG_INVENTORY · depth 24 · 1524 bytes · **replaced** — ENGINE: replaced: Windows dialog procedure of the bar; the engine draws the bar itself

### math (5/5 done)

- [x] `10a0:0000` inferred_sin · depth 6 · 93 bytes · **understood** — ENGINE: missing P021: Sine, cosine, fixed multiply, atan2 and vector length used to step along the true angle
- [x] `10a0:0080` inferred_fixmul14 · depth 6 · 62 bytes · **understood** — ENGINE: missing P021: Sine, cosine, fixed multiply, atan2 and vector length used to step along the true angle
- [x] `10a0:00be` inferred_atan2 · depth 6 · 221 bytes · **understood** — ENGINE: missing P021: Sine, cosine, fixed multiply, atan2 and vector length used to step along the true angle
- [x] `10a0:005e` inferred_cos · depth 7 · 33 bytes · **understood** — ENGINE: missing P021: Sine, cosine, fixed multiply, atan2 and vector length used to step along the true angle
- [x] `10a0:01ae` inferred_vector_length · depth 8 · 134 bytes · **understood** — length of (dx,dy) from the dominant component divided by cos/sin of the angle; the scale of the result is not settled (decompile drops a shift) | ENGINE: missing P021: Sine, cosine, fixed multiply, atan2 and vector length used to step along the true angle

### options (INI) (3/3 done)

- [x] `1030:0000` inferred_ini_write_int · depth 6 · 62 bytes · **replaced** — ENGINE: replaced P039: DARKSEED.INI access: ScummVM config
- [x] `1030:003e` inferred_ini_write_string · depth 6 · 43 bytes · **replaced** — ENGINE: replaced P039: DARKSEED.INI access: ScummVM config
- [x] `1030:006a` inferred_ini_get_int · depth 6 · 42 bytes · **replaced** — ENGINE: replaced P039: DARKSEED.INI access: ScummVM config

### resource (4/4 done)

- [x] `10b8:0368` inferred_lz_decompress_block · depth 0 · 129 bytes · **emu-compared** → `resources.cpp::GlueArchive::uncompressGlueChunk` — contract 10b8_0368; Ghidra mis-decodes (USE32 segment) | ENGINE: matches P004: Engine code run against the original on all 85 compressed glue files: identical inside the resources (emu_engine_glue.py) | emu_engine_glue.py: engine's own decompression code (verbatim C copy, ASan+UBSan) vs the original routine in Unicorn on all 85 compressed glue files: identical inside the resources
- [x] `1090:0068` inferred_mem_free · depth 6 · 76 bytes · **replaced** — GlobalHandle/Unlock/Free wrapper | ENGINE: replaced: C++ delete / free
- [x] `1090:0000` inferred_mem_alloc · depth 7 · 102 bytes · **replaced** — GlobalAlloc+Lock wrapper | ENGINE: replaced: C++ new / malloc
- [x] `1028:09f6` inferred_load_gfile_hdr · depth 8 · 336 bytes · **ported** → `resources.cpp::Resources::indexWindows` — contract 1028_09f6 | ENGINE: matches P003: Original routine run in Unicorn (emu_gfile.py): tables equal GFILE.HDR. Engine reads the same header, the 32-byte glue names (skips the other 32) and the 22-byte entries; it takes size and offset from each glue file's own directory instead of the header (same values, checked for the 85 compressed files by emu_engine_glue). Behaviour on a missing glue file differs: the engine fails the index (P003)

### resource layer (29/29 done)

- [x] `10d0:03f4` inferred_dos_findfirst · depth 2 · 122 bytes · **replaced** — ScummVM: Common::File::exists
- [x] `1028:0000` inferred_set_system_palette_mode · depth 6 · 124 bytes · **replaced** — ENGINE: replaced: Windows system palette mode and black system colours
- [x] `1028:007e` inferred_set_black_system_colors · depth 6 · 56 bytes · **replaced** — ENGINE: replaced: Windows system palette mode and black system colours
- [x] `1028:00b6` inferred_fixed_palette_store · depth 6 · 151 bytes · **replaced** — ENGINE: replaced: Windows system palette mode and black system colours
- [x] `1028:014e` inferred_reset_system_palette · depth 6 · 155 bytes · **replaced** — ENGINE: replaced: Windows system palette mode and black system colours
- [x] `1028:090e` inferred_register_window_class · depth 6 · 85 bytes · **replaced** — ENGINE: replaced: Game session and application start-up, window class
- [x] `1028:0964` inferred_speed_up_system_timer · depth 6 · 81 bytes · **replaced** — ENGINE: replaced D-TIMING: Speed up and restore the system timer (timeBeginPeriod)
- [x] `1028:09b6` inferred_restore_system_timer · depth 6 · 63 bytes · **replaced** — ENGINE: replaced D-TIMING: Speed up and restore the system timer (timeBeginPeriod)
- [x] `1028:0b48` inferred_find_missing_avi · depth 6 · 92 bytes · **understood** — ENGINE: unknown P033: Replacement name when the AVI is missing: check how the engine handles a missing video
- [x] `1030:0094` inferred_read_ini_string · depth 6 · 50 bytes · **replaced** — ENGINE: replaced P039: DARKSEED.INI access: ScummVM config
- [x] `1088:0350` inferred_glue_name_listed · depth 6 · 85 bytes · **understood** — ENGINE: notneeded: No caller found in the original; the shipped game uses gfile.hdr
- [x] `1088:04c8` inferred_normalize_name · depth 6 · 83 bytes · **ported** → `resources.cpp (ResourceMap, IgnoreCase_Hash)` — ENGINE: matches: Original upper-cases and pads to 12; engine compares names ignoring case. Same for the 12-character names of the index (checked: all 9291 names are upper case, 12 characters at most). Differs only for requested names longer than 12 characters, which the engine never asks for
- [x] `1088:0966` inferred_set_glue_not_loaded · depth 6 · 31 bytes · **understood** — ENGINE: notneeded: Bookkeeping flag of the original glue table
- [x] `1088:0986` inferred_set_glue_loaded · depth 6 · 31 bytes · **understood** — ENGINE: notneeded: Bookkeeping flag of the original glue table
- [x] `1098:0248` inferred_message_box · depth 6 · 44 bytes · **replaced** — ENGINE: replaced: ScummVM GUI message / error() (message box)
- [x] `1098:029e` inferred_read_huge · depth 6 · 134 bytes · **replaced** — ENGINE: replaced: Stream read (original reads in 0xfffe-byte chunks with a WaveMix keep-alive call)
- [x] `10d8:0052` inferred_compare_name12 · depth 6 · 97 bytes · **replaced** — ENGINE: replaced: Compare two 12-byte names
- [x] `1088:02ac` inferred_unload_glue_file · depth 7 · 161 bytes · **ported** → `resources.cpp::GlueArchive::clearUncompressedData` — ENGINE: matches P004: Engine frees every decoded glue at each room change (Events::roomGo) instead of one glue per room; only costs time
- [x] `1088:03a6` inferred_scan_glue_files · depth 7 · 290 bytes · **understood** — ENGINE: notneeded: No caller found; directory scan for glue files, not used by the shipped game
- [x] `1088:051c` inferred_find_entry · depth 7 · 267 bytes · **ported** → `resources.cpp (HashMap lookup)` — ENGINE: matches: Hash map instead of binary search over the sorted table; same result for names that exist
- [x] `1088:09a6` inferred_free_glue_table · depth 7 · 52 bytes · **replaced** — ENGINE: replaced: Frees the table; the engine owns its archives
- [x] `1098:0000` inferred_report_error · depth 7 · 123 bytes · **replaced** — ENGINE: replaced: ScummVM error() / warning(); the original builds a "where: what" message box
- [x] `1028:01ea` inferred_free_room_data · depth 8 · 485 bytes · **understood** — ENGINE: unknown: Frees a room and renames the 20 local variables AAAAAAAAAAA01..20, zeroing their values
- [x] `1088:0000` inferred_read_file_to · depth 8 · 61 bytes · **replaced** — wrapper for 1098:029e with error | ENGINE: replaced: ScummVM Common::File / SeekableReadStream reads
- [x] `1088:0892` inferred_get_file_size · depth 8 · 210 bytes · **replaced** — size of a resource by name | ENGINE: replaced: Stream size() of the opened resource
- [x] `1088:003e` inferred_load_glue_file · depth 10 · 620 bytes · **ported** → `resources.cpp::GlueArchive::uncompressGlue` — loads and LZ-decodes a whole glue file; read at asm level only in part | ENGINE: matches P004,P005: Engine code copied verbatim into a C test (re/port_tests/engine_glue.c, ASan+UBSan) and compared with the original routine on all 85 compressed glue files: every byte inside the resources is identical; 53 files differ in a few bytes after the last resource (stale reads, see contract 10b8:0368). No sanitizer errors. Largest decoded file 1.6 MB, so the engine's 10 MB assert never fires. Timing differs: the engine decodes a glue on first use
- [x] `1088:062c` inferred_make_alias_selector · depth 13 · 135 bytes · **replaced** — ENGINE: replaced: Win16 selector aliasing; the engine reads the resource out of the in-memory glue stream
- [x] `1088:06b4` inferred_load_file · depth 14 · 474 bytes · **ported** → `resources.cpp::Resources::getResource` — load resource by name; copies 22-byte entry record | ENGINE: differs P001,P002: Two differences: (1) a missing resource shows a message box and returns 0 in the original (silently when the name ends in "wav"), the engine calls error() and quits; (2) the engine tries a plain disk file with the resource name first, the original reads plain files only before the index is loaded. No resource name exists as a plain file in the Spanish copy (checked). Raw glue files are read straight from disk in both
- [x] `1098:0326` inferred_load_file_or_plain · depth 15 · 277 bytes · **ported** → `resources.cpp::Resources::getResource` — ENGINE: matches P002: Plain-file branch: engine always tries the plain file first, which covers fix.pal and OBJ files that the original reads this way before the index exists

### resource layer and errors (5/5 done)

- [x] `1098:007c` inferred_int_to_string · depth 6 · 139 bytes · **replaced** — ENGINE: replaced: int to string
- [x] `1098:0108` inferred_draw_text_outlined · depth 6 · 137 bytes · **understood** — ENGINE: unknown: Outlined and shadowed text with set colours: compare with the engine's text drawing and colours
- [x] `1098:0192` inferred_set_text_colors · depth 6 · 48 bytes · **understood** — ENGINE: unknown: Outlined and shadowed text with set colours: compare with the engine's text drawing and colours
- [x] `1098:01c2` inferred_draw_text_shadowed · depth 6 · 134 bytes · **understood** — ENGINE: unknown: Outlined and shadowed text with set colours: compare with the engine's text drawing and colours
- [x] `1098:0274` inferred_file_exists · depth 6 · 42 bytes · **replaced** — ENGINE: replaced: Common::File::exists

### rooms and cursors (6/6 done)

- [x] `1050:011a` inferred_set_object_next · depth 6 · 39 bytes · **understood** — ENGINE: notneeded: Linked-list and memory management of objects and wait chains
- [x] `1050:0142` inferred_remove_object · depth 7 · 410 bytes · **understood** — ENGINE: notneeded: Linked-list and memory management of objects and wait chains
- [x] `1050:0000` inferred_has_true_action · depth 8 · 97 bytes · **understood** — ENGINE: unknown P036: Any action with a true condition
- [x] `1050:02de` inferred_free_wait_chain · depth 8 · 123 bytes · **understood** — ENGINE: notneeded: Linked-list and memory management of objects and wait chains
- [x] `1050:0062` inferred_hover_flags · depth 9 · 184 bytes · **understood** — ENGINE: unknown P036: Which verbs the object under the pointer offers, to choose the cursor
- [x] `1050:035a` inferred_free_object_list · depth 9 · 518 bytes · **understood** — ENGINE: notneeded: Linked-list and memory management of objects and wait chains

### script and rooms (12/12 done)

- [x] `1048:03c4` inferred_skip_line · depth 6 · 104 bytes · **ported** → `script.cpp::ScriptChunk::parse; datfile.cpp` — ENGINE: differs P010,P011: Unknown keys ignored; OBJ_0307 workaround
- [x] `1048:0000` inferred_next_obj_token · depth 7 · 940 bytes · **ported** → `script.cpp::ScriptChunk::parse; datfile.cpp` — ENGINE: differs P010,P011: Unknown keys ignored; OBJ_0307 workaround
- [x] `1048:0b54` inferred_next_room_token · depth 7 · 1480 bytes · **ported** → `script.cpp::ScriptChunk::parse; datfile.cpp` — ENGINE: differs P010,P011: Unknown keys ignored; OBJ_0307 workaround
- [x] `1048:21b0` inferred_unload_room · depth 8 · 830 bytes · **understood** — room object helper, AAAAAAAAAAA%02d local variable names; unread | unloads the room: resets local variable slots 1..20 to placeholder names AAAAAAAAAAA%02d with value 0, frees entry list, sprite nodes (images through 1070:0136, scaled images, condition lists), mirror/palette arrays, the room record, the two Mike sprite records, then frees the room's glue file (1088:02ac) named GL00_%X%02d.000; details of each freed structure partly read | ENGINE: unknown: Frees the room and resets the 20 local variable names
- [x] `1048:114a` inferred_parse_sprite_section · depth 9 · 985 bytes · **ported** → `roomconfig.cpp::RoomConfigSprite::parseLine` — room section parser (uses inferred_next_room_token); unread | SPRITESTART section: COND starts a 0x685-byte sprite node (linked from room +0x39, next at node +0x681, state +0x67b = 100, condition list at +0xd); ANIM name at +0; EFFECT number +0x45 name +0x47; SPEECH number +0x54 name +0x56; STATUS six numbers at +0x67..+0x71 (flags, ?, ?, list number (+0x6d), frame count (+0x6f), ?); SEQUENCE list into +0x27b (default 1..count); STARTINDEX/ENDINDEX (+0x63/+0x65, default 0..count-1); SPRITEIDX into +0x67b; error 'Too many frames in one animation!' above 128 frames; LOADCOND/LOOPCOND/LOOPPOINT/POSX/POSY/SCALEVAL partly read | ENGINE: differs P013,P014: Sprite section: default sequence, draw list, hold and loop meaning to re-check
- [x] `1048:156a` inferred_parse_mirror_section · depth 9 · 640 bytes · **ported** → `roomconfig.cpp::RoomConfigMirror` — room section parser (uses inferred_next_room_token); unread | MIRRORSTART section; unread in detail | MIRRORSTART section: COND/COND2 nodes, CLIPXY (4 numbers), SCALEVAL via 1060:0c44/0d2e, POSX/POSY via 1060:0f1c into per-mirror arrays; mirror record layout not resolved | ENGINE: differs P026: Mirror section parsed but never applied
- [x] `1048:17ea` inferred_parse_palette_section · depth 9 · 275 bytes · **ported** → `roomconfig.cpp::RoomConfigPalette` — room section parser, sprites (SEQUENCE=, SPEECH=, CHANGE=, ENDINDEX=); unread | PALETTESTART section: COND/COND2 list nodes, STARTINDEX/ENDINDEX numbers; destination fields near room +0xfe2 not located | ENGINE: differs P025: Palette section parsed but never applied
- [x] `1048:18fe` inferred_parse_music_section · depth 9 · 253 bytes · **ported** → `roomconfig.cpp::RoomConfigMusic` — room section parser, music (MUSICEND=); unread | MUSICSTART section: COND list node, MIDI name; destination array in the room record not located | ENGINE: matches: Nov reading: first entry whose conditions hold plays; checked with music.cpp
- [x] `1048:042c` inferred_parse_action_block · depth 16 · 1237 bytes · **ported** → `script.cpp::ScriptChunk::parse` — reads lines with inferred_next_obj_token until the end token given as argument; fills a 150-byte action record per COND (XYROOM 5 numbers, TEXT loads NAME.txt, EFFECT/SPEECH/PICTURE/MIDI/DIALOG/CURSOR strings, ANIM 5 numbers + name, CHANGE/SPEECHVAR/COND2/WAITUNTIL term lists, DESTROY sets +0xc); partly read | ENGINE: differs P010,P012: Action block parser
- [x] `1048:19fc` inferred_parse_entry_section · depth 16 · 1327 bytes · **understood** — runs animations or talk entries (Speaker, SysTalking, LastAction, SysMapBlock, 'Too many frames in one animation!'); unread | ENTRYSTART section: uses the object lexer, handles From/XYRoom/Change/etc.; unread in detail | ENGINE: unknown: Entry section: split of the five XYRoom numbers vs the two record layouts not checked
- [x] `1048:093e` inferred_load_obj_file · depth 17 · 531 bytes · **ported** → `objects.cpp::ObjectContainer::parse` — builds OBJ_%04d.dat, loads and parses it; parser not read | ENGINE: differs P010,P011: Object file loader
- [x] `1048:1f6e` inferred_load_room · depth 17 · 572 bytes · **understood** — loads a room: builds ROOM%04d.DAT, loads mask and palette; unread | ENGINE: unknown: Room loader: header keys not compared line by line

### startup (2/2 done)

- [x] `1028:03d0` inferred_init_game_session · depth 20 · 917 bytes · **replaced** — loads GL00_WLK.000 and GL00_TXT.000 by name, GameVar.IDX, OBJ_9999.dat, fix.pal; sets up cursors and a timer; partly read | ENGINE: replaced: Game session and application start-up, window class
- [x] `1028:0766` inferred_app_init · depth 21 · 422 bytes · **replaced** — reads [DIRECTORY] CD from DARKSEED.INI into the install-directory buffers, calls load_gfile_hdr, creates the window; partly read | ENGINE: replaced: Game session and application start-up, window class

### startup and C runtime (85/85 done)

- [x] `10d0:01d1` _c_exit · depth 0 · 15 bytes · **replaced** — ScummVM: none
- [x] `10d0:0241` _ctermsub · depth 0 · 41 bytes · **replaced** — ScummVM: none
- [x] `10d0:026a` _initterm · depth 0 · 19 bytes · **replaced** — ScummVM: none
- [x] `10d0:02d2` _aFahdiff · depth 0 · 32 bytes · **replaced** — ScummVM: pointer arithmetic
- [x] `10d0:034f` srand · depth 0 · 25 bytes · **replaced** — ScummVM: Common::RandomSource
- [x] `10d0:039b` _nop · depth 0 · 1 bytes · **replaced** — ScummVM: none
- [x] `10d0:03e2` _dos_findnext · depth 0 · 18 bytes · **replaced** — ScummVM: Common::File / FSNode listing
- [x] `10d0:0490` _aFldiv · depth 0 · 154 bytes · **replaced** — ScummVM: native 32-bit divide
- [x] `10d0:052a` _aFlmul · depth 0 · 50 bytes · **replaced** — ScummVM: native 32-bit multiply
- [x] `10d0:055c` _aFuldiv · depth 0 · 95 bytes · **replaced** — ScummVM: native 32-bit divide
- [x] `10d0:05bc` _fmemset · depth 0 · 72 bytes · **replaced** — ScummVM: memset
- [x] `10d0:0604` _fstrnicmp · depth 0 · 88 bytes · **replaced** — ScummVM: scumm_strnicmp
- [x] `10d0:0943` _dosmaperr · depth 0 · 38 bytes · **replaced** — ScummVM: none
- [x] `10d0:0e82` _va_int · depth 0 · 8 bytes · **replaced** — ScummVM: none
- [x] `10d0:0e8a` _va_long · depth 0 · 12 bytes · **replaced** — ScummVM: none
- [x] `10d0:0f17` _ultoa_core · depth 0 · 49 bytes · **replaced** — ScummVM: none
- [x] `10d0:0f48` _output_tail · depth 0 · 11 bytes · **replaced** — ScummVM: none
- [x] `10d0:0f54` abort · depth 0 · 33 bytes · **replaced** — ScummVM: error()
- [x] `10d0:0f76` _stub_ret · depth 0 · 5 bytes · **replaced** — ScummVM: none
- [x] `10d0:0f82` _NMSG_TEXT · depth 0 · 55 bytes · **replaced** — ScummVM: none
- [x] `10d0:12ec` _stackavail · depth 0 · 20 bytes · **replaced** — ScummVM: none
- [x] `10d0:13f2` _heap_last · depth 0 · 32 bytes · **replaced** — ScummVM: new / malloc
- [x] `10d0:14df` _nop2 · depth 0 · 1 bytes · **replaced** — ScummVM: none
- [x] `10d0:155d` _nop3 · depth 0 · 1 bytes · **replaced** — ScummVM: none
- [x] `10d0:155e` _nmalloc · depth 0 · 91 bytes · **replaced** — ScummVM: new / malloc
- [x] `10d0:15b9` _nop4 · depth 0 · 1 bytes · **replaced** — ScummVM: none
- [x] `10d0:15ba` _nfree · depth 0 · 26 bytes · **replaced** — ScummVM: free
- [x] `10d0:1641` _nmsize · depth 0 · 21 bytes · **replaced** — ScummVM: none
- [x] `10d0:1693` _nop5 · depth 0 · 1 bytes · **replaced** — ScummVM: none
- [x] `10d0:1787` _nop6 · depth 0 · 1 bytes · **replaced** — ScummVM: none
- [x] `10d0:1824` _dos_close · depth 0 · 55 bytes · **replaced** — ScummVM: Common::File::close
- [x] `10d0:185c` _strcat_far · depth 0 · 63 bytes · **replaced** — ScummVM: strcat / Common::String
- [x] `10d0:189c` _strcpy_far · depth 0 · 50 bytes · **replaced** — ScummVM: strcpy / Common::String
- [x] `10d0:18ea` _nop7 · depth 0 · 2 bytes · **replaced** — ScummVM: none
- [x] `10d0:18ec` _remove · depth 0 · 34 bytes · **replaced** — ScummVM: none (the game never deletes files)
- [x] `10d0:193e` _itoa_core · depth 0 · 83 bytes · **replaced** — ScummVM: Common::String::format
- [x] `10d0:01e0` _doexit · depth 1 · 97 bytes · **replaced** — ScummVM: Engine::quit
- [x] `10d0:0368` rand · depth 1 · 51 bytes · **replaced** — ScummVM: Common::RandomSource
- [x] `10d0:046e` _aFlmulIP · depth 1 · 34 bytes · **replaced** — ScummVM: native 32-bit multiply
- [x] `10d0:0919` _dosret0 · depth 1 · 18 bytes · **replaced** — ScummVM: none
- [x] `10d0:092b` _dosretax · depth 1 · 18 bytes · **replaced** — ScummVM: none
- [x] `10d0:0e96` _va_ptr · depth 1 · 29 bytes · **replaced** — ScummVM: none
- [x] `10d0:0f7b` _fatal_exit_20 · depth 1 · 6 bytes · **replaced** — ScummVM: error()
- [x] `10d0:1024` _getbuf · depth 1 · 67 bytes · **replaced** — ScummVM: none
- [x] `10d0:15d4` _nrealloc · depth 1 · 106 bytes · **replaced** — ScummVM: realloc
- [x] `10d0:17f8` _freebuf · depth 1 · 44 bytes · **replaced** — ScummVM: none
- [x] `10d0:18ce` _itoa · depth 1 · 27 bytes · **replaced** — ScummVM: Common::String::format
- [x] `10d0:01a3` exit · depth 2 · 14 bytes · **replaced** — ScummVM: Engine::quit / destructor
- [x] `10d0:01b1` _exit · depth 2 · 15 bytes · **replaced** — ScummVM: Engine::quit
- [x] `10d0:01c0` _cexit · depth 2 · 17 bytes · **replaced** — ScummVM: none
- [x] `10d0:0fb9` _NMSG_WRITE · depth 2 · 61 bytes · **replaced** — ScummVM: none
- [x] `10d0:1068` _lseek · depth 2 · 212 bytes · **replaced** — ScummVM: Common::SeekableReadStream::seek
- [x] `10d0:1216` _write_block · depth 2 · 100 bytes · **replaced** — ScummVM: Common::WriteStream
- [x] `10d0:127a` _write_done · depth 2 · 14 bytes · **replaced** — ScummVM: none
- [x] `10d0:1288` _write_direct · depth 2 · 78 bytes · **replaced** — ScummVM: Common::WriteStream
- [x] `10d0:190e` _dos_commit · depth 2 · 36 bytes · **replaced** — ScummVM: none
- [x] `10d0:0688` _FF_MSGBANNER · depth 3 · 35 bytes · **replaced** — ScummVM: none
- [x] `10d0:1788` _commit · depth 3 · 111 bytes · **replaced** — ScummVM: none
- [x] `10d0:08c9` _amsg_exit · depth 4 · 80 bytes · **replaced** — ScummVM: error()
- [x] `10d0:029e` _chkstk · depth 5 · 51 bytes · **replaced** — ScummVM: none (native stack)
- [x] `10d0:06ac` _fatal_exit_2 · depth 5 · 6 bytes · **replaced** — ScummVM: error()
- [x] `10d0:0ff6` _nmalloc_check · depth 5 · 45 bytes · **replaced** — ScummVM: new / malloc
- [x] `10d0:138c` _heap_grow · depth 5 · 102 bytes · **replaced** — ScummVM: new / malloc
- [x] `10d0:00c4` _cinit · depth 6 · 223 bytes · **replaced** — ScummVM: none (runtime start-up)
- [x] `10d0:06b2` _setargv · depth 6 · 385 bytes · **replaced** — ScummVM: none
- [x] `10d0:0834` _setenvp · depth 6 · 144 bytes · **replaced** — ScummVM: none
- [x] `10d0:113c` _write · depth 6 · 218 bytes · **replaced** — ScummVM: Common::WriteStream
- [x] `10d0:1300` _heap_search · depth 6 · 140 bytes · **replaced** — ScummVM: new / malloc
- [x] `10d8:0000` inferred_stricmp · depth 6 · 81 bytes · **replaced** — ScummVM: scumm_stricmp
- [x] `10d0:096a` _flsbuf · depth 7 · 242 bytes · **replaced** — ScummVM: Common::WriteStream
- [x] `10d0:1468` _heap_release · depth 7 · 118 bytes · **replaced** — ScummVM: free
- [x] `10d0:0eb3` _putc_stream · depth 8 · 42 bytes · **replaced** — ScummVM: none
- [x] `10d0:1412` _heap_free_all · depth 8 · 85 bytes · **replaced** — ScummVM: free
- [x] `10d0:1694` fclose_core · depth 8 · 241 bytes · **replaced** — ScummVM: Common::File::close
- [x] `10d0:0edd` _write_chars · depth 9 · 30 bytes · **replaced** — ScummVM: none
- [x] `10d0:0efb` _write_pad · depth 9 · 28 bytes · **replaced** — ScummVM: none
- [x] `10d0:14f4` _flsall · depth 9 · 104 bytes · **replaced** — ScummVM: none
- [x] `10d0:1656` _fcloseall · depth 9 · 60 bytes · **replaced** — ScummVM: none
- [x] `10d0:0a6c` _output · depth 10 · 1046 bytes · **replaced** — ScummVM: Common::String::format
- [x] `10d0:14e0` _flushall_stub · depth 10 · 19 bytes · **replaced** — ScummVM: none
- [x] `10d0:02f2` _sprintf · depth 11 · 92 bytes · **replaced** — ScummVM: Common::String::format
- [x] `10d0:12d6` _flushall · depth 11 · 22 bytes · **replaced** — ScummVM: none
- [x] `10d0:039c` _assert · depth 12 · 70 bytes · **replaced** — ScummVM: error()
- [x] `10d0:065c` _WinMain_stub · depth 23 · 44 bytes · **replaced** — ScummVM: none
- [x] `10d0:001a` _astart · depth 24 · 177 bytes · **replaced** — ScummVM: the engine constructor and run loop

### text and cursors (6/6 done)

- [x] `1058:0ca4` inferred_video_destination_text · depth 6 · 102 bytes · **ported** → `movie.cpp::Movie::play` — ENGINE: differs P033: Builds the video player command with placement (320 by 240 top-left, centred, doubled)
- [x] `1058:0000` inferred_show_subtitle · depth 11 · 479 bytes · **understood** — ENGINE: unknown P031: Subtitle of a speech line and its wait
- [x] `1058:0be2` inferred_change_room · depth 20 · 193 bytes · **understood** — ENGINE: unknown P033: Room change
- [x] `1058:0abc` inferred_click_look · depth 23 · 37 bytes · **understood** — ENGINE: unknown P036: Click handling: walk first rule, verb lists, special rooms
- [x] `1058:0ae2` inferred_click_use · depth 23 · 37 bytes · **understood** — ENGINE: unknown P036: Click handling: walk first rule, verb lists, special rooms
- [x] `1058:0b08` inferred_click_go · depth 23 · 217 bytes · **understood** — ENGINE: unknown P036: Click handling: walk first rule, verb lists, special rooms

### unassigned (6/6 done)

- [x] `1020:0000` inferred_resample_rows · depth 6 · 258 bytes · **understood** — ENGINE: unknown P042: Nearest-pixel resampling (plain and mirrored); engine scaling method not compared
- [x] `1020:0102` inferred_resample_rows_mirrored · depth 6 · 321 bytes · **understood** — ENGINE: unknown P042: Nearest-pixel resampling (plain and mirrored); engine scaling method not compared
- [x] `1020:0244` inferred_resample_rows_sheared · depth 6 · 570 bytes · **understood** — ENGINE: unknown P042: Sheared resampling variants: see where they are used (mirror effect?)
- [x] `1020:0480` inferred_resample_rows_sheared_mirrored · depth 6 · 470 bytes · **understood** — ENGINE: unknown P042: Sheared resampling variants: see where they are used (mirror effect?)
- [x] `1020:0a14` inferred_bit_length · depth 6 · 44 bytes · **understood** — ENGINE: notneeded: bit_length helper
- [x] `1020:0a40` inferred_dissolve_step · depth 7 · 229 bytes · **understood** — ENGINE: unknown P043: Pixel dissolve between two pictures (transition?): find the callers; the engine has no dissolve

### walking (3/3 done)

- [x] `1040:0000` inferred_walk_line_clear · depth 6 · 280 bytes · **ported** → `pathfinder.cpp::Pathfinder::isStraightLine` — ENGINE: differs P019: Original: straight line between two cells crosses only walkable cells; the engine has its own line test over 8-direction cells
- [x] `1040:011a` inferred_find_walk_path · depth 9 · 1860 bytes · **ported** → `pathfinder.cpp::Pathfinder::findPath` — path search on the 80x48 grid: fills DS:3eba from the walk grid (cell > SysMapBlock = walkable), snaps blocked start/target cells to the nearest walkable cell with a 4-neighbour breadth-first search, then searches the path; path extraction into DS:3cb2 not read | ENGINE: differs P019,P020: 4-direction BFS with border and string pulling; engine uses IDA*
- [x] `1010:07c6` inferred_start_walk · depth 10 · 220 bytes · **ported** → `mike.cpp::Mike::go` — ENGINE: differs P019,P021: Converts the click to grid cells and starts the path search, or sets the target facing

