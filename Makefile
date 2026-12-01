######################################
# CHESS 47 - DMCP5 program for SwissMicros DM42n
# Based on the SwissMicros DMCP5_SDK Makefile (BSD-3)
######################################
TARGET = CHESS47
# make                 the .pg5; the USB is DMCP5's serial console (needs DMCP5 3.58 or later: the .pg5 has IFC 18)
# make sim             the PC simulator (build/sim)

ifdef DEBUG
DEBUG = 1
endif

BUILD_DIR = build
PYTHON ?= python3
XQ_ENGINE ?=

######################################
# Sources
######################################
C_INCLUDES += -Idmcp -Isrc
C_SOURCES  += dmcp/sys/pgm_syscalls.c
ASM_SOURCES = dmcp/startup_pgm.s

# DMCP5 3.58's serial console (IFC 18, the official SDK's dmcp.h): the moves on channel 2, the screen streamed by DMCP
C_SOURCES += src/main.c src/engine.c src/xq_engine.c src/sercon.c

#######################################
# Toolchain
#######################################
CC      = arm-none-eabi-gcc
AS      = arm-none-eabi-gcc -x assembler-with-cpp
OBJCOPY = arm-none-eabi-objcopy
SIZE    = arm-none-eabi-size

C_DEFS  += -D__weak="__attribute__((weak))" -D__packed="__attribute__((__packed__))"
CPUFLAGS += -mthumb -march=armv7e-m -mfloat-abi=hard -mfpu=fpv4-sp-d16

CFLAGS  = -std=gnu11 $(CPUFLAGS) $(C_DEFS) $(C_INCLUDES) -Wall -fdata-sections -ffunction-sections
CFLAGS += -Wno-misleading-indentation
ifeq ($(DEBUG), 1)
CFLAGS += -O0 -g -DDEBUG
else
CFLAGS += -O2 -g
endif
CFLAGS += -MD -MP -MF .dep/$(@F).d

LDSCRIPT = stm32_program.ld
LDFLAGS  = $(CPUFLAGS) -T$(LDSCRIPT) -Wl,-Map=$(BUILD_DIR)/$(TARGET).map,--cref -Wl,--gc-sections \
           -Wl,--wrap=_malloc_r -g

all: $(BUILD_DIR)/$(TARGET).pg5

OBJECTS  = $(addprefix $(BUILD_DIR)/,$(notdir $(C_SOURCES:.c=.o)))
vpath %.c $(sort $(dir $(C_SOURCES)))
OBJECTS += $(addprefix $(BUILD_DIR)/,$(notdir $(ASM_SOURCES:.s=.o)))
vpath %.s $(sort $(dir $(ASM_SOURCES)))

$(BUILD_DIR)/%.o: %.c Makefile | $(BUILD_DIR)
	$(CC) -c $(CFLAGS) $< -o $@

$(BUILD_DIR)/%.o: %.s Makefile | $(BUILD_DIR)
	$(AS) -c $(CFLAGS) $< -o $@

$(BUILD_DIR)/$(TARGET).elf: $(OBJECTS) Makefile
	$(CC) $(OBJECTS) $(LDFLAGS) -o $@

# QSPI CRC is compiled into the program header: if it changes, rebuild once.
$(BUILD_DIR)/$(TARGET).pg5: $(BUILD_DIR)/$(TARGET).elf tools/pg5tool.py
	$(OBJCOPY) --remove-section .qspi -O binary $< $(BUILD_DIR)/$(TARGET)_flash.bin
	$(OBJCOPY) --only-section   .qspi -O binary $< $(BUILD_DIR)/$(TARGET)_qspi.bin
	@if ! $(PYTHON) tools/pg5tool.py qspi $(BUILD_DIR)/$(TARGET)_qspi.bin src/qspi_crc.h; then \
	   rm -f $(BUILD_DIR)/pgm_syscalls.o $<; $(MAKE) --no-print-directory $@; exit $$?; fi
	$(PYTHON) tools/pg5tool.py pg5 $(BUILD_DIR)/$(TARGET)_flash.bin $@
	$(SIZE) $<

$(BUILD_DIR):
	mkdir -p $@

# PC test: perft + search
test: test/perft.c src/engine.c src/engine.h
	gcc -std=gnu11 -O2 -Wall -o $(BUILD_DIR)/perft test/perft.c src/engine.c && $(BUILD_DIR)/perft

# Xiangqi: perft from the start (the published counts); against Fairy-Stockfish (pyffish: perft and WXF) or a UCI
# engine (make xq-test XQ_ENGINE=~/opt/Pikafish/src/pikafish: perft) on 120
# random positions against Fairy-Stockfish; the chess search unchanged by the shared search.inc (test/bench_chess.txt)
xq-test:
	mkdir -p $(BUILD_DIR)
	gcc -std=gnu11 -O2 -Wall -o $(BUILD_DIR)/xq_perft test/xq_perft.c src/engine.c src/xq_engine.c && $(BUILD_DIR)/xq_perft
	gcc -std=gnu11 -O2 -Wall -o $(BUILD_DIR)/xq_wxf test/xq_wxf.c src/engine.c src/xq_engine.c
	gcc -std=gnu11 -O2 -Wall -o $(BUILD_DIR)/bench test/bench.c src/engine.c && $(BUILD_DIR)/bench > $(BUILD_DIR)/bench.txt \
	  && diff $(BUILD_DIR)/bench.txt test/bench_chess.txt && echo "chess search unchanged"
	XQ_ENGINE=$(XQ_ENGINE) $(PYTHON) test/xq_check.py 120
.PHONY: xq-test

# Puzzles 47 (src/puzzles.h) proven with python-chess and Stockfish: each mate exact with its one key, each study's
# first move the only one that keeps the result (a few minutes); test/test_puzzles.py plays them in the simulator
puzzle-test:
	$(PYTHON) tools/puzzles_check.py
.PHONY: puzzle-test

clean:
	-rm -fR .dep $(BUILD_DIR)

-include $(shell mkdir .dep 2>/dev/null) $(wildcard .dep/*)

.PHONY: clean all test

# the PC simulator: real main.c + engine.c against a fake DMCP layer (test/sim); its USB writes ./acm.out, reads ./acm.in
# test/sim/sercon_sim.c plays DMCP's serial console
sim:
	mkdir -p $(BUILD_DIR)
	gcc -std=gnu11 -O2 -w '-D__packed=__attribute__((__packed__))' '-D__weak=__attribute__((weak))' -DCHESS47_SIM \
	    -Itest/sim -Isrc -o $(BUILD_DIR)/sim test/sim/sim.c src/main.c src/engine.c src/xq_engine.c \
	    src/sercon.c test/sim/sercon_sim.c
.PHONY: sim
