-- In-game op 0x30 string viewer for Catch! Kimochi Sensation (SLPS-02712).
-- Cold-boots directly into Prologue (idx 45, sec 40662) skipping both FMVs, waits for the
-- real dialogue window (op 0x30) to open, then injects each string from VIEW_LIST (a Lua file
-- returning { { id = "...", hex = "..." }, ... }) into the window's staging buffer, lets the
-- game's own op 0x30 VWF renderer draw it, shoots each page, and logs "TEXT <id>" for textcover.py.
-- No --debugger required (runs at full headless speed).
--
-- Driven by tools/debug/view_strings.py:
--   python -X utf8 tools/debug/view_strings.py --rom build/kimochi_en.cue --out work/qa/viewer_check --sec 40662 --limit 8

local mem = PCSX.getMemPtr()

local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function r16(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256
end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w16(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
end
local function w32(a, v)
  local o = a % 0x200000
  mem[o]     = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216) % 256
end

local BOOT_BASE      = 0x80185470
local BOOT_SIZE      = 0x0000199e
local TASK_LIST_HEAD = 0x8018f74c
local NAME_FAMILY    = 0x801b4c20
local SYS_MODE_ADDR  = 0x801b4c3a
local SYS_SCENE_ADDR = 0x801b4c3c
local SYS_SUB_ADDR   = 0x801b4c3e
local PROLOGUE_SIZE  = 58768
local HEAP_LOW_END   = 0x8018f7c8
local SCRATCH_BUF    = 0x800c0000

local MOVED = { sizes = {} }
if not JP then
  local ok, t = pcall(dofile, ROOT .. "work/moved.lua")
  if ok and t and t.sizes then MOVED = t end
end
local function same_size(got, want)
  if got == want then return true end
  for _, s in ipairs(MOVED.sizes[want] or {}) do
    if got == s then return true end
  end
  return false
end

-- Window struct offsets (verified in docs/re/text.md & disassembly of 0x801623f0..0x80163d00)
local WIN_FLAGS      = 0x34    -- u16: bit 4 (0x10)=wait btn, bit 6 (0x40)=wait frames, bit 8 (0x100)=^L clear, bit 9 (0x200)=^M newline
local WIN_CURSOR     = 0x1040  -- u32: 2-byte step cursor into current string
local WIN_COUNT      = 0x1044  -- u32: sprite/glyph count on current page
local WIN_STR_PTR    = 0x108c  -- u32: RAM pointer to active string
local WIN_SPEED      = 0x1098  -- u16: typing speed (0xffff = instant)
local WIN_DELAY      = 0x109c  -- u16: frame delay counter
local WIN_WAIT_F     = 0x10a4  -- u8:  ^wxx wait-frames counter

if not VIEW_LIST or VIEW_LIST == "" then
  error("string_viewer.lua: set --var \"VIEW_LIST='path/to/list.lua'\"")
end
local ITEMS = dofile(VIEW_LIST)
if #ITEMS == 0 then error("string_viewer.lua: empty VIEW_LIST") end

local function hex_to_bytes(h)
  local t = {}
  for i = 1, #h, 2 do
    t[#t + 1] = tonumber(h:sub(i, i + 1), 16)
  end
  return t
end

local function write_bytes(addr, bytes)
  local o = addr % 0x200000
  for i = 1, #bytes do
    mem[o + i - 1] = bytes[i]
  end
  mem[o + #bytes] = 0
end

local function find_dialogue_window()
  local cur = r32(TASK_LIST_HEAD)
  local guard = 0
  while cur >= 0x80010000 and cur < 0x80200000 and guard < 64 do
    local base = r32(cur + 0x40)
    local win  = r32(cur + 0x44)
    if base >= 0x80010000 and base < 0x80200000 and same_size(r32(base), PROLOGUE_SIZE)
       and win >= 0x80010000 and win < 0x80200000 then
      local sptr = r32(win + WIN_STR_PTR)
      if sptr >= 0x80010000 and sptr < 0x80200000 and (r16(win + WIN_FLAGS) & 0x10) ~= 0 then
        return win, sptr
      end
    end
    cur = r32(cur + 0x50)
    guard = guard + 1
  end
  return nil, nil
end

local boot_patched = false
local state_written = false
local active_win = nil
local str_buf = nil
local idx = 1
local phase = "boot"   -- "boot" -> "inject" -> "wait_draw" -> "settle" -> "done"
local wait_until = 0
local logged = {}

L.on_frame(function(n)
  -- Boot directly into Prologue (idx 45)
  if not boot_patched and r32(BOOT_BASE) == BOOT_SIZE then
    w32(BOOT_BASE + 0x0060, 0x00000004)
    w32(BOOT_BASE + 0x0064, 0x00000070)
    w32(BOOT_BASE + 0x0078, 0x00000004)
    w32(BOOT_BASE + 0x007c, 0x00000114)
    boot_patched = true
  end
  if boot_patched and not state_written and peek(NAME_FAMILY) ~= 0 then
    w16(SYS_MODE_ADDR, 0)
    w16(SYS_SCENE_ADDR, 45)
    w16(SYS_SUB_ADDR, 0)
    state_written = true
  end

  if phase == "boot" then
    -- The stress run reuses the nameplate coordinates. Blank its first
    -- literal in RAM before the separate speaker task caches that sprite.
    if ITEMS[1].rect and state_written and n < 1520 then
      for slot = 0,31 do
        local base = r32(0x801a71a8 + slot*4)
        if base >= 0x80010000 and base < 0x801f0000 and same_size(r32(base), PROLOGUE_SIZE) then
          w32(base + 0x958, 0x40814081)
        end
      end
    end
    if state_written and n >= 1520 then
      local win, sptr = find_dialogue_window()
      if win then
        active_win = win
        -- For cover runs, hide the separate host speaker nameplate window ("Hidehiko") without touching script bytecode
        if ITEMS[1].x then
          local cur = r32(TASK_LIST_HEAD)
          local guard = 0
          while cur >= 0x80010000 and cur < 0x80200000 and guard < 64 do
            local w = r32(cur + 0x44)
            if w >= 0x80010000 and w < 0x80200000 and w ~= active_win and r32(w + WIN_COUNT) > 0 then
              w32(w + WIN_COUNT, 0)
            end
            cur = r32(cur + 0x50)
            guard = guard + 1
          end
        end
        local heap_end = r32(HEAP_LOW_END)
        str_buf = (ITEMS[1].x and heap_end < SCRATCH_BUF - 0x4000) and SCRATCH_BUF or sptr
        phase = "inject"
        L.log(string.format("VIEWER_READY frame=%d win=0x%08x buf=0x%08x heap=0x%08x items=%d", n, win, str_buf, heap_end, #ITEMS))
        L.log(string.format("WINDOW x=%d y=%d w=%d h=%d pc=%d pl=%d", r16(win+12), r16(win+14),
          r16(win+0x1090), r16(win+0x1092), peek(win+0x10a0), peek(win+0x10a1)))
      end
    end
    return
  end

  if phase == "inject" then
    if idx > #ITEMS then
      phase = "done"
      L.log("VIEWER_DONE shown=" .. tostring(#ITEMS) .. " frame=" .. tostring(n))
      L.stop()
      return
    end
    local it = ITEMS[idx]
    -- Optional marker probe. Replay the op 30/0a rectangle on the live window.
    if it.rect then
      local x, y, w, h = table.unpack(it.rect)
      w16(active_win + 0xc, x)
      w16(active_win + 0xe, y)
      w16(active_win + 0x1090, w)
      w16(active_win + 0x1092, h)
    elseif it.x then
      w16(active_win + 0xc, it.x)
      w16(active_win + 0xe, it.y)
      w16(active_win + 0x1090, it.w)
      w16(active_win + 0x1092, it.h)
      poke(active_win + 0x10a0, it.pc)
      poke(active_win + 0x10a1, it.pl)
    end
    -- Prepend "^l^C808080^b" (clear box, reset default white color & dim tint) and append "^L" (pause) + NUL
    -- 5e 6c = "^l", 5e 43 38 30 38 30 38 30 = "^C808080", 5e 62 = "^b", 5e 4c = "^L"
    local payload = hex_to_bytes("5e6c5e433830383038305e62" .. it.hex .. "5e4c")
    write_bytes(str_buf, payload)
    w32(active_win + WIN_STR_PTR, str_buf)
    w32(active_win + WIN_CURSOR, 0)
    w16(active_win + WIN_SPEED, 0xffff)
    w16(active_win + WIN_DELAY, 0)
    poke(active_win + WIN_WAIT_F, 0)
    -- Clear wait-button (bit 4), wait-frames (bit 6), ^L (bit 8), ^M (bit 9)
    local fl = r16(active_win + WIN_FLAGS)
    w16(active_win + WIN_FLAGS, fl & (~0x0350))
    wait_until = n + 2
    phase = "wait_draw"
    return
  end

  if phase == "wait_draw" then
    -- Fast-forward any ^wxx frame waits inside the string
    if (r16(active_win + WIN_FLAGS) & 0x40) ~= 0 then
      poke(active_win + WIN_WAIT_F, 1)
    end
    if n >= wait_until and ((r16(active_win + WIN_FLAGS) & 0x10) ~= 0 or n >= wait_until + 45) then
      -- Wait 6 frames for PS1 double-buffered GPU display list to present the newly drawn glyphs (shot = false: no picture)
      if ITEMS[idx].shot == false then
        wait_until = n
      else
        wait_until = n + (ITEMS[idx].rect and 12 or 6)
      end
      phase = "settle"
    end
    return
  end

  if phase == "settle" then
    if n >= wait_until then
      local it = ITEMS[idx]
      local px, py = r16(active_win + 0x1094), r16(active_win + 0x1096)
      if it.rect then
        L.log(string.format("PEN %s %d %d", it.id, px, py))
      end
      if it.shot ~= false then
        L.shot(it.shot or string.format("s%04d", idx))
      end
      if it.x then
        L.log(string.format("MEASURE %s x=%d y=%d count=%d flags=%d", it.id,
          px - r16(active_win + 0xc), py - r16(active_win + 0xe),
          r32(active_win + WIN_COUNT), r16(active_win + WIN_FLAGS)))
      end
      for _, text in ipairs(it.texts or { it.id }) do
        if not logged[text] then
          L.log("TEXT " .. text)
          logged[text] = true
        end
      end
      idx = idx + 1
      phase = "inject"
    end
  end
end)
