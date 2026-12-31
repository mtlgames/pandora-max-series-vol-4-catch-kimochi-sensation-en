-- Debug warp for Pandora Max Series Vol. 4: Catch! Kimochi Sensation (SLPS-02712).
-- Cold-boots directly into any scene, menu, map, minigame, Omake mode, card, or ending
-- by patching BOOT VM bytecode (0x80185470) in RAM after BIOS loads SLPS_027.12, skipping
-- both opening FMVs (PANDORA.STR + CATCHOP.STR) while preserving all boot initialization.
-- No --debugger required (runs at full headless speed).
--
-- Usage:
--   python -X utf8 tools/skill.py emu.py build/kimochi_en.cue --out work/qa/warp \
--       --script tools/debug/warp.lua --var "SCENE='prologue'" --frames 1500 --smoke
--
-- Options (--var NAME=1):
--   GOD=1    Keep quiz/minigame hearts/timers topped up (where applicable)
--   NOENC=1  Reserved (no random encounters in this title)
--   FAST=1   Instant text speed (0x801b4c38 = 0xFFFF)
--
-- Compatible with scene_states.py regen (SCENE_FLAG / SCENE_VAL -> SCENE_OK / SCENE_FAIL)
-- and --sav-cases (no SCENE -> runs cheats + flag monitor only, no warp).

local mem = PCSX.getMemPtr()

local function peek(a)
  return mem[a % 0x200000]
end
local function poke(a, v)
  mem[a % 0x200000] = v % 256
end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w32(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216) % 256
end
local function w16(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
end

-- Key verified RAM addresses (docs/re/disc.md, docs/re/archives.md, docs/re/text.md)
local BOOT_BASE       = 0x80185470  -- Embedded boot VM script (word 0 = 0x0000199e)
local BOOT_SIZE       = 0x0000199e
local TASK_LIST_HEAD  = 0x8018f74c  -- Active VM task linked list head (0x801a88a0)
local NAME_FAMILY     = 0x801b4c20  -- Default family name (non-zero once op 0x31 sub 0x10 init finishes)
local TEXT_SPEED_ADDR = 0x801b4c38  -- u16 message speed (0xFFFF = instant)
local SYS_MODE_ADDR   = 0x801b4c3a  -- op 0x31 slot 8: MAIN_HUB mode (0=story, 1=map, 3=chibi)
local SYS_SCENE_ADDR  = 0x801b4c3c  -- op 0x31 slot 9: MAIN_HUB scene index (0..1207 / map 0..4 / chibi 0..27)
local SYS_SUB_ADDR    = 0x801b4c3e  -- op 0x31 slot 10: MAIN_HUB sub-index

-- Scene definitions:
--   boot_target : byte offset in BOOT to jump to at +0x0078 (nil = normal Title at +0x0078)
--   dref        : optional DataRef loc ((cnt<<24)|sec) replacing BOOT's OMAKE_HUB slot (+0x01ec)
--   mode/idx/sub: MAIN_HUB op 0x31 slots 8/9/10 (when boot_target == 0x0114)
--   unlock      : true -> set all gallery/omake/ending unlock bitmasks after boot init
--   expect_size : byte_size (word 0) of target script; warp confirms active in VM task list
--   script_patch: optional { {off, w0, w1}, ... } applied once target script appears in VM task list
local SCENES = {
  -- Core menus & system screens
  title              = { boot_target = nil,    expect_size = 49120 },
  options            = { boot_target = 0x01f4, expect_size = 4696 },
  saveload           = { boot_target = 0x0144, expect_size = 27156 },
  save_screen        = { boot_target = 0x01cc, dref = 0x0e00647e, mode = 0, idx = 45, expect_size = 28048 },
  data_convert       = { boot_target = 0x0114, mode = 0, idx = 1203, expect_size = 49124 },
  name_entry         = { boot_target = 0x0114, mode = 0, idx = 29,   expect_size = 41352 },
  credits            = { boot_target = 0x0224, expect_size = 231172 },
  trailer_gochachiru = { boot_target = 0x01cc, dref = 0x5300e5a0, expect_size = 167988 },
  trailer_dkg        = { boot_target = 0x01cc, dref = 0x6d00e476, expect_size = 221516 },
  trailer_mansion    = { boot_target = 0x01cc, dref = 0x8300deda, expect_size = 268136 },
  trailer_rubbish    = { boot_target = 0x01cc, dref = 0x3900e4e3, expect_size = 115984 },
  trailer_rubbish2   = { boot_target = 0x01cc, dref = 0x2400e5f3, expect_size = 72772 },
  trailer_layoff     = { boot_target = 0x01cc, dref = 0x5e00e51c, expect_size = 190952 },
  trailer_pupa       = { boot_target = 0x01cc, dref = 0x2600e57a, expect_size = 76436 },
  trailer_oni        = { boot_target = 0x01cc, dref = 0x5400e617, expect_size = 171752 },
  ep4_card           = {
    boot_target = 0x01cc, dref = 0x1a0075bb, expect_size = 53032,
    script_patch = { { 0x02e4, 0, 0x070078a4 } },  -- run real Episode 4 card script (sec 30884)
  },
  ep5_card           = {
    boot_target = 0x01cc, dref = 0x1a0075bb, expect_size = 53032,
    script_patch = { { 0x02e4, 0, 0x070078ab } },  -- run real Episode 5 card script (sec 30891)
  },
  ep6_card           = {
    boot_target = 0x01cc, dref = 0x1a0075bb, expect_size = 53032,
    script_patch = { { 0x02e4, 0, 0x070078b2 } },  -- run real Episode 6 card script (sec 30898)
  },
  debug_menu         = {
    boot_target = 0x0114, mode = 0, idx = 45, expect_size = 2136,
    hub_patch = { { 0x0040, 0x00000004, 0x00000048 } },  -- skip GOTO +0x00bc -> run sec 39217
  },

  -- Main story, dialogue, endings, quiz, chibi, maps, inventory
  prologue           = { boot_target = 0x0114, mode = 0, idx = 45,   expect_size = 58768 },
  story_school       = { boot_target = 0x0114, mode = 0, idx = 55,   expect_size = 38404 },
  story_fanclub      = { boot_target = 0x0114, mode = 0, idx = 28,   expect_size = 26744 },
  story_mid          = { boot_target = 0x0114, mode = 0, idx = 400,  expect_size = 19432 },
  story_late         = { boot_target = 0x0114, mode = 0, idx = 800,  expect_size = 24248 },
  story_quiz         = { boot_target = 0x0114, mode = 0, idx = 26,   expect_size = 68132 },
  final_showdown     = {
    boot_target = 0x0114, mode = 0, idx = 6, expect_size = 61420,
    script_patch = { { 0x008c, 0x00000004, 0x000000a4 } },  -- skip pre-showdown SAVE prompt
  },
  ending_route       = {
    boot_target = 0x0114, mode = 0, idx = 1, expect_size = 51344,
    script_patch = { { 0x00b0, 0x00000004, 0x000000c8 } },  -- skip pre-ending SAVE prompt
  },
  chibi_0            = { boot_target = 0x0114, mode = 3, idx = 0,    expect_size = 87232 },
  chibi_1            = { boot_target = 0x0114, mode = 3, idx = 1,    expect_size = 276440 },
  town_map           = { boot_target = 0x0114, mode = 1, idx = 0,    expect_size = 110344 },
  school_1f          = { boot_target = 0x0114, mode = 1, idx = 1,    expect_size = 156416 },
  school_2f          = { boot_target = 0x0114, mode = 1, idx = 2,    expect_size = 9400 },
  school_3f          = { boot_target = 0x0114, mode = 1, idx = 3,    expect_size = 9428 },
  school_4f          = { boot_target = 0x0114, mode = 1, idx = 4,    expect_size = 10168 },
  item_menu          = { boot_target = 0x01cc, dref = 0x080061a4, unlock = true, expect_size = 14980 },

  -- Omake (Extras) Hub + all 9 modes (all unlocks enabled)
  omake_hub          = {
    boot_target = 0x01cc, unlock = true, expect_size = 24160,
    script_patch = { { 0x0014, 0x00000004, 0x0000001c } },  -- skip "load clear data?" prompt
  },
  omake_gals_room    = { boot_target = 0x01cc, dref = 0x0a006599, unlock = true, expect_size = 18756 },
  omake_gaiden       = { boot_target = 0x01cc, dref = 0x04006595, unlock = true, expect_size = 8096 },
  omake_photo        = { boot_target = 0x01cc, dref = 0x4e006547, unlock = true, expect_size = 159316 },
  omake_minigames    = { boot_target = 0x01cc, dref = 0x02006545, unlock = true, expect_size = 2396 },
  omake_gallery      = { boot_target = 0x01cc, dref = 0x0c006539, unlock = true, expect_size = 23668 },
  omake_sound        = { boot_target = 0x01cc, dref = 0x06006533, unlock = true, expect_size = 11598 },
  omake_info         = { boot_target = 0x01cc, dref = 0x0600652d, unlock = true, expect_size = 11708 },
  omake_trailers     = { boot_target = 0x01cc, dref = 0x0b006522, unlock = true, expect_size = 21888 },
  omake_gochachiru   = { boot_target = 0x01cc, dref = 0x1f006503, unlock = true, expect_size = 62552 },

  -- All 5 Minigames
  minigame_quiz      = { boot_target = 0x01cc, dref = 0x0f0097db, unlock = true, expect_size = 29632 },
  minigame_foresight = { boot_target = 0x01cc, dref = 0x4c00e3dd, unlock = true, expect_size = 153852 },
  minigame_obstacle  = { boot_target = 0x01cc, dref = 0x0400980c, unlock = true, expect_size = 6444 },
  minigame_rainbow   = { boot_target = 0x01cc, dref = 0x0100e475, unlock = true, expect_size = 1472 },
  minigame_placement = { boot_target = 0x01cc, dref = 0x17006e38, unlock = true, expect_size = 46140 },

  -- Pandora MAX Information Corner guides & Illustration Gallery / 4-Koma
  guide_vol1         = { boot_target = 0x01cc, dref = 0x11001486, unlock = true, expect_size = 34072 },
  guide_vol2         = { boot_target = 0x01cc, dref = 0x0d001479, unlock = true, expect_size = 26084 },
  guide_vol3         = { boot_target = 0x01cc, dref = 0x10001469, unlock = true, expect_size = 31380 },
  omake_illust       = { boot_target = 0x01cc, dref = 0x0d001454, unlock = true, expect_size = 25228 },
}

local SCRIPT_SLOTS    = 0x801a71a8  -- op 0x09 sub 1 loaded script pointer table

-- The scenes below name scripts by their Japanese size and place; tools/insert.py lists where the English ones went.
-- --var JP=1: the disc is the original or the marker build.
local MOVED = { sizes = {}, refs = {} }
if not JP then
  local ok, t = pcall(dofile, ROOT .. "work/moved.lua")
  if ok then MOVED = t else L.log("WARP no work/moved.lua: " .. tostring(t)) end
end
local function same_size(got, want)
  if got == want then return true end
  for _, s in ipairs(MOVED.sizes[want] or {}) do
    if got == s then return true end
  end
  return false
end

local function find_script_in_slots(want_sz)
  for i = 0, 31 do
    local base = r32(SCRIPT_SLOTS + i * 4)
    if base >= 0x80010000 and base < 0x80200000 and same_size(r32(base), want_sz) then
      return base
    end
  end
  return nil
end

local function find_task_by_size(want_sz)
  local cur = r32(TASK_LIST_HEAD)
  local guard = 0
  while cur >= 0x80010000 and cur < 0x80200000 and guard < 32 do
    local base = r32(cur + 0x40)
    if base >= 0x80010000 and base < 0x80200000 and same_size(r32(base), want_sz) then
      return cur, base
    end
    cur = r32(cur + 0x50)
    guard = guard + 1
  end
  return nil, nil
end

local function cheats()
  if FAST and peek(NAME_FAMILY) ~= 0 then
    w16(TEXT_SPEED_ADDR, 0xffff)
  end
end

-- Any story scene: --var IDX=64 --var SIZE=<byte_size, word 0 of its script> (index: tbl/units.tsv `order`, -5000 for the finale)
if IDX ~= nil then
  SCENE = "idx"
  SCENES.idx = { boot_target = 0x0114, mode = 0, idx = tonumber(IDX), expect_size = tonumber(SIZE) }
end
-- Any direct script by DataRef: --var WARP_DREF=0x... --var WARP_SIZE=<byte_size>
if WARP_DREF ~= nil then
  SCENE = (SCENE ~= nil and SCENE ~= "") and SCENE or "dref"
  SCENES[SCENE] = { boot_target = 0x01cc, dref = tonumber(WARP_DREF), expect_size = tonumber(WARP_SIZE), unlock = true }
end
-- Any caption / episode / ending card script played via Prologue's opening card slot (s40662+0x9350):
-- --var CARD_DREF=0x...
if CARD_DREF ~= nil then
  SCENE = (SCENE ~= nil and SCENE ~= "") and SCENE or "card"
  local cd = tonumber(CARD_DREF)
  SCENES[SCENE] = {
    boot_target = 0x0114, mode = 0, idx = 45, expect_size = 58768,
    script_patch = { { 0x934c, 0, MOVED.refs[cd] or cd } },
  }
end
local cfg = (SCENE ~= nil and SCENE ~= "") and SCENES[SCENE] or nil
if SCENE ~= nil and SCENE ~= "" and not cfg then
  error("warp.lua: unknown scene " .. tostring(SCENE))
end

local no_warp = (cfg == nil)
local boot_patched = false
local state_written = false
local hub_patched = false
local script_patched = false
local warped = no_warp
local last = nil

L.on_frame(function(n)
  cheats()

  if not no_warp then
    -- Stage 1: as soon as SLPS_027.12 is loaded into RAM, patch BOOT bytecode to skip FMVs
    if not boot_patched and r32(BOOT_BASE) == BOOT_SIZE then
      w32(BOOT_BASE + 0x0060, 0x00000004)  -- GOTO +0x0070 (skip PANDORA.STR & CATCHOP.STR)
      w32(BOOT_BASE + 0x0064, 0x00000070)
      if cfg.boot_target then
        w32(BOOT_BASE + 0x0078, 0x00000004)
        w32(BOOT_BASE + 0x007c, cfg.boot_target)
      end
      if cfg.dref then
        w32(BOOT_BASE + 0x01ec, 0)
        w32(BOOT_BASE + 0x01f0, MOVED.refs[cfg.dref] or cfg.dref)
      end
      boot_patched = true
      L.log("WARP_BOOT " .. SCENE .. " frame " .. n)
    end

    -- Stage 2: after op 0x31 sub 0x10 initializes default name/globals, write scene slots & unlocks
    if boot_patched and not state_written and peek(NAME_FAMILY) ~= 0 then
      if cfg.unlock then
        for a = 0x801a7320, 0x801a741f do poke(a, 0xff) end
        for a = 0x801b4c44, 0x801b4f4f do poke(a, 0xff) end
        for a = 0x801b4f50, 0x801b4f9f do poke(a, 0xff) end
      end
      if cfg.idx ~= nil then
        w16(SYS_MODE_ADDR, cfg.mode or 0)
        w16(SYS_SCENE_ADDR, cfg.idx)
        w16(SYS_SUB_ADDR, cfg.sub or 0)
      end
      state_written = true
      L.log("WARP_STATE " .. SCENE .. " frame " .. n)
    end

    -- Optional Stage 2b: patch MAIN_HUB bytecode once loaded (e.g. debug_menu)
    if state_written and cfg.hub_patch and not hub_patched then
      local _, base = find_task_by_size(32264)
      if base then
        for _, p in ipairs(cfg.hub_patch) do
          w32(base + p[1], p[2])
          w32(base + p[1] + 4, p[3])
        end
        hub_patched = true
      end
    end

    -- Optional Stage 2c: patch target script as soon as op 0x09 DMA lands in SCRIPT_SLOTS (before first instruction!)
    if state_written and cfg.script_patch and not script_patched then
      local base = find_script_in_slots(cfg.expect_size)
      if base then
        for _, p in ipairs(cfg.script_patch) do
          w32(base + p[1], p[2])
          w32(base + p[1] + 4, p[3])
        end
        script_patched = true
      end
    end

    -- Stage 3: confirm target script is active in the VM task list (and apply optional patch)
    if state_written and not warped then
      local _, base = find_task_by_size(cfg.expect_size)
      if base then
        if cfg.script_patch and not script_patched then
          for _, p in ipairs(cfg.script_patch) do
            w32(base + p[1], p[2])
            w32(base + p[1] + 4, p[3])
          end
          script_patched = true
        end
        warped = true
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    end
  end

  if SCENE_FLAG then
    local ok = warped and (peek(SCENE_FLAG) == SCENE_VAL)
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
