-- Log what a run shows: SHOWN <count> for each new text a live op 0x30 window holds,
-- TASKS when the VM task list empties/fills, and HEAP peak usage (0x80010000..0x8013ff40).
-- For tools/tour.py and heap peak verification.
local ram = PCSX.getMemPtr()
local function u8(a) return ram[a % 0x200000] end
local function u16(a) local o = a % 0x200000; return ram[o] + ram[o + 1] * 256 end
local function u32(a)
  local o = a % 0x200000
  return ram[o] + ram[o + 1] * 256 + ram[o + 2] * 65536 + ram[o + 3] * 16777216
end
local function valid(a) return a >= 0x80010000 and a < 0x80200000 end

local TASK_LIST_HEAD = 0x8018f74c
local HEAP_BASE      = 0x80010000
local HEAP_LOW_END   = 0x8018f7c8  -- 0xfc($gp): low heap frontier (grows up)
local HEAP_LOW_LIM   = 0x8018f7c0  -- 0xf4($gp): low heap limit (~0x8013ff40)
local HEAP_HI_END    = 0x8018f7b8  -- 0xec($gp): high heap frontier (grows down)
local HEAP_MAX_REQ   = 0x8018f7c4  -- 0xf8($gp): largest single malloc

local seen, count, last = {}, 0, -1
local peak_low, min_gap, max_req, logged_heap = 0, 0x200000, 0, 0

L.on_frame(function(frame)
  if frame < 900 or frame % 2 == 1 then return end

  -- Track heap peak across the run
  local low = u32(HEAP_LOW_END)
  local lim = u32(HEAP_LOW_LIM)
  local req = u32(HEAP_MAX_REQ)
  if low >= HEAP_BASE and low <= 0x80140000 and lim > low and lim <= 0x80140000 then
    local used = low - HEAP_BASE
    local gap = lim - low
    if used > peak_low then peak_low = used end
    if gap < min_gap then min_gap = gap end
    if req > max_req then max_req = req end
    if peak_low > logged_heap + 4096 or frame % 600 == 0 then
      logged_heap = peak_low
      L.log(string.format("HEAP frame=%d used=%d peak=%d min_gap=%d max_req=%d hi=0x%08x",
        frame, used, peak_low, min_gap, max_req, u32(HEAP_HI_END)))
    end
  end

  -- Track unique op 0x30 strings shown
  local task, tasks = u32(TASK_LIST_HEAD), 0
  while valid(task) and tasks < 64 do
    tasks = tasks + 1
    local w = u32(task + 0x44)
    if valid(w) then
      local bw = u16(w + 0x1090)
      local s = u32(w + 0x108c)
      if bw > 0 and bw <= 320 and valid(s) and u8(s) ~= 0 then
        local key = s
        for i = 0, 23 do key = (key * 31 + u8(s + i)) % 4294967291 end
        if not seen[key] then
          seen[key] = true
          count = count + 1
          L.log("SHOWN " .. count .. " frame " .. frame)
        end
      end
    end
    task = u32(task + 0x50)
  end
  if (tasks == 0) ~= (last == 0) then L.log("TASKS " .. tasks .. " frame " .. frame) end
  last = tasks
end)
