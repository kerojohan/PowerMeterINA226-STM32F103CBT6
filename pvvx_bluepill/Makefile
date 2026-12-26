TOOLCHAIN ?= arm-none-eabi-
CC := $(TOOLCHAIN)gcc
AS := $(TOOLCHAIN)gcc
OBJCOPY := $(TOOLCHAIN)objcopy
SIZE := $(TOOLCHAIN)size
ROOT := source/STM32F103
BUILD := build
CFLAGS := -mcpu=cortex-m3 -mthumb -mfloat-abi=soft -ffunction-sections -fdata-sections -Os -g3 -Wall -Wextra -Wno-unused-parameter -DSTM32F10X_MD -DUSE_STDPERIPH_DRIVER -DUSE_STLINK_CHINA -DHSE_VALUE=8000000 -I$(ROOT)/Core -I$(ROOT)/Main -I$(ROOT)/STM32F10x_StdPeriph_Driver -I$(ROOT)/STM32_USB-FS-Device_Driver
LDFLAGS := -mcpu=cortex-m3 -mthumb -mfloat-abi=soft -T$(ROOT)/pvvx_bluepill.ld -Wl,--gc-sections --specs=nosys.specs
CSRC := $(wildcard $(ROOT)/Main/*.c) $(wildcard $(ROOT)/STM32F10x_StdPeriph_Driver/*.c) $(wildcard $(ROOT)/STM32_USB-FS-Device_Driver/*.c) $(ROOT)/Main/system_stm32f10x.c
OBJ := $(patsubst %.c,$(BUILD)/%.o,$(CSRC)) $(BUILD)/$(ROOT)/Core/startup_stm32f103xb.o

all: $(BUILD)/pvvx_bluepill.elf $(BUILD)/pvvx_bluepill.bin $(BUILD)/pvvx_bluepill.hex

$(BUILD)/%.o: %.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD)/$(ROOT)/Core/startup_stm32f103xb.o: $(ROOT)/Core/startup_stm32f103xb.s
	@mkdir -p $(dir $@)
	$(AS) $(CFLAGS) -c $< -o $@

$(BUILD)/pvvx_bluepill.elf: $(OBJ)
	$(CC) $(LDFLAGS) $^ -o $@

$(BUILD)/pvvx_bluepill.bin: $(BUILD)/pvvx_bluepill.elf
	$(OBJCOPY) -O binary $< $@

$(BUILD)/pvvx_bluepill.hex: $(BUILD)/pvvx_bluepill.elf
	$(OBJCOPY) -O ihex $< $@

size: $(BUILD)/pvvx_bluepill.elf
	$(SIZE) $<

clean:
	rm -rf $(BUILD)
