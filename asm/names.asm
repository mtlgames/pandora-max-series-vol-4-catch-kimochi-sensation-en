; The hero's names, eight letters long.
;
; The game keeps each name in 8 bytes (family 801b4c20, given 801b4c29, both + NUL) and in the save, as four
; two-byte characters. Here a plain letter takes one byte (its ASCII code), so eight fit; kana and kanji keep two bytes,
; so names from Japanese saves still work. Everything outside the two slots goes on using two-byte characters:
;   name_set    script text -> slot   (opcode 31 01, mode 0: name entry and the default names)
;   name_get    slot -> eight cells   (mode 1, 1 and 2: name entry's two fields)
;   name_title  slot -> eight cells   (mode 1, 3: the first cells of the memory card title, full-width for the BIOS)
;   name_next   the text engine's ^N reader: next character of a slot
; The code sits in a library function nothing calls or points at (8016cf80, 796 bytes; docs/re/names.md).

.psx
.open "SLPS_027.12", 0x8013f800

FAMILY equ 0x801b4c20
GIVEN  equ 0x801b4c29
LETTERS equ 0x849e              ; the new letters start here with a space (tools/english.py)

.org 0x80166d30                 ; mode 0: family
    jal name_set
.org 0x80166d64                 ; mode 0: given
    jal name_set
.org 0x80166ef0                 ; the lengths the scripts can ask for: characters, not bytes
    jal name_length
.org 0x80166f0c
    jal name_length
.org 0x80167038                 ; mode 1, 1
    jal name_get
.org 0x80167074                 ; mode 1, 2
    jal name_get
.org 0x80167084                 ; mode 1, 3
    lw v1, 0x78(fp)
    lw a1, 0x7c(fp)
    lw v1, 0x40(v1)
    lw a0, 4(a1)
    jal name_title
    addu a0, a0, v1
    j 0x80167120
    nop
.org 0x80168540                 ; lengths of the default names, Hidehiko and Satomi
    addiu v0, zero, 8
.org 0x8016854c
    addiu v0, zero, 6

.org 0x801643c0                 ; ^N and ^T: next character of the inserted string
    lw a0, 0x48(fp)
    jal name_next
    nop
    j 0x80164628
    sh v0, 0x4c(fp)
.org 0x80165268                 ; its end: the index counts bytes now
    move a0, v1

.org 0x8015f3e4                 ; default space between letters 0, not 1 (the letters bring their outline)
    addiu v1, zero, 0

.org 0x8016cf80
.area 796

; a0 = slot, a1 = text
name_set:
    move t0, a0
    addiu t1, a0, 8
@@next:
    lbu t2, 0(a1)
    addiu a1, a1, 1
    beqz t2, @@trim
    sltiu t3, t2, 0x80
    bnez t3, @@letter
    nop
    lbu t3, 0(a1)
    addiu a1, a1, 1
    sll t4, t2, 8
    or t4, t4, t3
    la t5, plain
@@range:
    lhu t6, 0(t5)               ; first code
    lhu t7, 2(t5)               ; how many
    nop
    beqz t7, @@pair
    subu t6, t4, t6
    sltu t7, t6, t7
    bnez t7, @@found
    lhu t8, 4(t5)               ; ASCII of the first
    b @@range
    addiu t5, t5, 6
@@found:
    nop                         ; t8 is loaded in the delay slot of the jump here
    addu t2, t6, t8
@@letter:
    sltu t3, t0, t1
    beqz t3, @@trim
    nop
    sb t2, 0(t0)
    b @@next
    addiu t0, t0, 1
@@pair:
    addiu t3, t0, 1
    sltu t3, t3, t1
    beqz t3, @@trim
    nop
    sb t2, 0(t0)
    sb t4, 1(t0)
    b @@next
    addiu t0, t0, 2
@@trim:
    beq t0, a0, @@clear
    addiu t2, zero, 0x20
    lbu t3, -1(t0)
    nop
    bne t3, t2, @@clear
    nop
    b @@trim
    addiu t0, t0, -1
@@clear:
    sb zero, 0(t0)
    bne t0, t1, @@clear
    addiu t0, t0, 1
    jr ra
    nop

; a0 = 17 bytes, a1 = slot
name_get:
    addiu t9, zero, 8
@@next:
    lbu t2, 0(a1)
    addiu t0, zero, 0x8140
    beqz t2, @@store
    sltiu t3, t2, 0x80
    beqz t3, @@pair
    addiu a1, a1, 1
    b @@store
    addiu t0, t2, LETTERS - 0x20
@@pair:
    lbu t3, 0(a1)
    addiu a1, a1, 1
    sll t0, t2, 8
    or t0, t0, t3
@@store:
    srl t3, t0, 8
    sb t3, 0(a0)
    sb t0, 1(a0)
    addiu t9, t9, -1
    bnez t9, @@next
    addiu a0, a0, 2
    jr ra
    sb zero, 0(a0)

; a0 = 16 bytes: the given name alone, there are only eight cells
name_title:
    la a1, GIVEN
    addiu t9, zero, 8
@@next:
    lbu t2, 0(a1)
    addiu t0, zero, 0x8140
    beqz t2, @@store
    sltiu t3, t2, 0x80
    beqz t3, @@pair
    addiu a1, a1, 1
    la t5, plain
@@range:
    lhu t6, 4(t5)               ; ASCII of the first
    lhu t7, 2(t5)               ; how many
    nop
    beqz t7, @@store
    subu t6, t2, t6
    sltu t7, t6, t7
    bnez t7, @@found
    lhu t8, 0(t5)
    b @@range
    addiu t5, t5, 6
@@found:
    nop
    b @@store
    addu t0, t6, t8
@@pair:
    lbu t3, 0(a1)
    addiu a1, a1, 1
    sll t0, t2, 8
    or t0, t0, t3
@@store:
    srl t3, t0, 8
    sb t3, 0(a0)
    sb t0, 1(a0)
    addiu t9, t9, -1
    bnez t9, @@next
    addiu a0, a0, 2
    jr ra
    nop

; a0 = slot; v0 = twice its characters
name_length:
    move v0, zero
@@next:
    lbu t2, 0(a0)
    addiu a0, a0, 1
    beqz t2, @@end
    sltiu t3, t2, 0x80
    bnez t3, @@next
    addiu v0, v0, 2
    b @@next
    addiu a0, a0, 1
@@end:
    jr ra
    nop

; a0 = text window; v0 = character
name_next:
    lbu t0, 0x10a5(a0)
    lbu t1, 0x10a6(a0)
    sll t0, t0, 2
    addu t0, t0, a0
    lw t0, 0x1048(t0)
    addiu t4, t1, 1
    addu t0, t0, t1
    lbu t2, 0(t0)
    nop
    sltiu t3, t2, 0x80
    bnez t3, @@store
    addiu v0, t2, LETTERS - 0x20
    lbu t3, 1(t0)
    addiu t4, t1, 2
    sll v0, t2, 8
    or v0, v0, t3
@@store:
    jr ra
    sb t4, 0x10a6(a0)

.align 2
plain:                          ; two-byte code, how many, ASCII
    .halfword 0x8260, 26, 0x41
    .halfword 0x8281, 26, 0x61
    .halfword 0x824f, 10, 0x30
    .halfword 0x8144, 1, 0x2e   ; . - ' ! ?
    .halfword 0x817c, 1, 0x2d
    .halfword 0x8166, 1, 0x27
    .halfword 0x8149, 1, 0x21
    .halfword 0x8148, 1, 0x3f
    .halfword 0x849e, 95, 0x20
    .halfword 0x8140, 1, 0x20
    .halfword 0, 0, 0
.endarea

.org 0x801409e4                 ; default names, copied straight into the slots
    .ascii "Satomi"
    .fill 3, 0
.org 0x801409f0
    .ascii "Hidehiko"
    .fill 1, 0
.org 0x80186cbc
    .ascii "Satomi"
    .fill 3, 0
.org 0x80186cc8
    .ascii "Hidehiko"
    .fill 1, 0

.close
