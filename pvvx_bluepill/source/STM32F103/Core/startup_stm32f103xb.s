  .syntax unified
  .cpu cortex-m3
  .thumb

  .global g_pfnVectors
  .global Default_Handler
  .type g_pfnVectors, %object
  .section .isr_vector,"a",%progbits
  .align 2

g_pfnVectors:
  .word _estack
  .word Reset_Handler
  .word NMI_Handler
  .word HardFault_Handler
  .word MemManage_Handler
  .word BusFault_Handler
  .word UsageFault_Handler
  .word 0
  .word 0
  .word 0
  .word 0
  .word SVC_Handler
  .word DebugMon_Handler
  .word 0
  .word PendSV_Handler
  .word SysTick_Handler
  .word WWDG_IRQHandler
  .word PVD_IRQHandler
  .word TAMPER_IRQHandler
  .word RTC_IRQHandler
  .word FLASH_IRQHandler
  .word RCC_IRQHandler
  .word EXTI0_IRQHandler
  .word EXTI1_IRQHandler
  .word EXTI2_IRQHandler
  .word EXTI3_IRQHandler
  .word EXTI4_IRQHandler
  .word DMA1_Channel1_IRQHandler
  .word DMA1_Channel2_IRQHandler
  .word DMA1_Channel3_IRQHandler
  .word DMA1_Channel4_IRQHandler
  .word DMA1_Channel5_IRQHandler
  .word DMA1_Channel6_IRQHandler
  .word DMA1_Channel7_IRQHandler
  .word ADC1_2_IRQHandler
  .word USB_HP_CAN1_TX_IRQHandler
  .word USB_LP_CAN1_RX0_IRQHandler
  .word CAN1_RX1_IRQHandler
  .word CAN1_SCE_IRQHandler
  .word EXTI9_5_IRQHandler
  .word TIM1_BRK_IRQHandler
  .word TIM1_UP_IRQHandler
  .word TIM1_TRG_COM_IRQHandler
  .word TIM1_CC_IRQHandler
  .word TIM2_IRQHandler
  .word TIM3_IRQHandler
  .word TIM4_IRQHandler
  .word I2C1_EV_IRQHandler
  .word I2C1_ER_IRQHandler
  .word I2C2_EV_IRQHandler
  .word I2C2_ER_IRQHandler
  .word SPI1_IRQHandler
  .word SPI2_IRQHandler
  .word USART1_IRQHandler
  .word USART2_IRQHandler
  .word USART3_IRQHandler
  .word EXTI15_10_IRQHandler
  .word RTCAlarm_IRQHandler
  .word USBWakeUp_IRQHandler
  .word TIM8_BRK_IRQHandler
  .word TIM8_UP_IRQHandler
  .word TIM8_TRG_COM_IRQHandler
  .word TIM8_CC_IRQHandler
  .word ADC3_IRQHandler
  .word FSMC_IRQHandler
  .word SDIO_IRQHandler
  .word TIM5_IRQHandler
  .word SPI3_IRQHandler
  .word UART4_IRQHandler
  .word UART5_IRQHandler
  .word TIM6_IRQHandler
  .word TIM7_IRQHandler
  .word DMA2_Channel1_IRQHandler
  .word DMA2_Channel2_IRQHandler
  .word DMA2_Channel3_IRQHandler
  .word DMA2_Channel4_5_IRQHandler

  .size g_pfnVectors, . - g_pfnVectors

  .text
  .thumb_func
  .weak Reset_Handler
  .type Reset_Handler, %function
Reset_Handler:
  ldr r0, =_sidata
  ldr r1, =_sdata
  ldr r2, =_edata
1:
  cmp r1, r2
  bcc 2f
  b 3f
2:
  ldr r3, [r0], #4
  str r3, [r1], #4
  b 1b
3:
  ldr r1, =_sbss
  ldr r2, =_ebss
  movs r3, #0
4:
  cmp r1, r2
  bcc 5f
  b 6f
5:
  str r3, [r1], #4
  b 4b
6:
  bl SystemInit
  bl main
7:
  b 7b

  .weak NMI_Handler,HardFault_Handler,MemManage_Handler,BusFault_Handler,UsageFault_Handler
  .weak SVC_Handler,DebugMon_Handler,PendSV_Handler,SysTick_Handler
  .weak WWDG_IRQHandler,PVD_IRQHandler,TAMPER_IRQHandler,RTC_IRQHandler,FLASH_IRQHandler,RCC_IRQHandler
  .weak EXTI0_IRQHandler,EXTI1_IRQHandler,EXTI2_IRQHandler,EXTI3_IRQHandler,EXTI4_IRQHandler
  .weak DMA1_Channel1_IRQHandler,DMA1_Channel2_IRQHandler,DMA1_Channel3_IRQHandler,DMA1_Channel4_IRQHandler
  .weak DMA1_Channel5_IRQHandler,DMA1_Channel6_IRQHandler,DMA1_Channel7_IRQHandler,ADC1_2_IRQHandler
  .weak USB_HP_CAN1_TX_IRQHandler,USB_LP_CAN1_RX0_IRQHandler,CAN1_RX1_IRQHandler,CAN1_SCE_IRQHandler
  .weak EXTI9_5_IRQHandler,TIM1_BRK_IRQHandler,TIM1_UP_IRQHandler,TIM1_TRG_COM_IRQHandler,TIM1_CC_IRQHandler
  .weak TIM2_IRQHandler,TIM3_IRQHandler,TIM4_IRQHandler,I2C1_EV_IRQHandler,I2C1_ER_IRQHandler,I2C2_EV_IRQHandler,I2C2_ER_IRQHandler
  .weak SPI1_IRQHandler,SPI2_IRQHandler,USART1_IRQHandler,USART2_IRQHandler,USART3_IRQHandler,EXTI15_10_IRQHandler
  .weak RTCAlarm_IRQHandler,USBWakeUp_IRQHandler,TIM8_BRK_IRQHandler,TIM8_UP_IRQHandler,TIM8_TRG_COM_IRQHandler
  .weak TIM8_CC_IRQHandler,ADC3_IRQHandler,FSMC_IRQHandler,SDIO_IRQHandler,TIM5_IRQHandler,SPI3_IRQHandler,UART4_IRQHandler
  .weak UART5_IRQHandler,TIM6_IRQHandler,TIM7_IRQHandler,DMA2_Channel1_IRQHandler,DMA2_Channel2_IRQHandler,DMA2_Channel3_IRQHandler
  .weak DMA2_Channel4_5_IRQHandler
  .set NMI_Handler,Default_Handler
  .set HardFault_Handler,Default_Handler
  .set MemManage_Handler,Default_Handler
  .set BusFault_Handler,Default_Handler
  .set UsageFault_Handler,Default_Handler
  .set SVC_Handler,Default_Handler
  .set DebugMon_Handler,Default_Handler
  .set PendSV_Handler,Default_Handler
  .set SysTick_Handler,Default_Handler
  .set WWDG_IRQHandler,Default_Handler
  .set PVD_IRQHandler,Default_Handler
  .set TAMPER_IRQHandler,Default_Handler
  .set RTC_IRQHandler,Default_Handler
  .set FLASH_IRQHandler,Default_Handler
  .set RCC_IRQHandler,Default_Handler
  .set EXTI0_IRQHandler,Default_Handler
  .set EXTI1_IRQHandler,Default_Handler
  .set EXTI2_IRQHandler,Default_Handler
  .set EXTI3_IRQHandler,Default_Handler
  .set EXTI4_IRQHandler,Default_Handler
  .set DMA1_Channel1_IRQHandler,Default_Handler
  .set DMA1_Channel2_IRQHandler,Default_Handler
  .set DMA1_Channel3_IRQHandler,Default_Handler
  .set DMA1_Channel4_IRQHandler,Default_Handler
  .set DMA1_Channel5_IRQHandler,Default_Handler
  .set DMA1_Channel6_IRQHandler,Default_Handler
  .set DMA1_Channel7_IRQHandler,Default_Handler
  .set ADC1_2_IRQHandler,Default_Handler
  .set USB_HP_CAN1_TX_IRQHandler,Default_Handler
  .set USB_LP_CAN1_RX0_IRQHandler,Default_Handler
  .set CAN1_RX1_IRQHandler,Default_Handler
  .set CAN1_SCE_IRQHandler,Default_Handler
  .set EXTI9_5_IRQHandler,Default_Handler
  .set TIM1_BRK_IRQHandler,Default_Handler
  .set TIM1_UP_IRQHandler,Default_Handler
  .set TIM1_TRG_COM_IRQHandler,Default_Handler
  .set TIM1_CC_IRQHandler,Default_Handler
  .set TIM2_IRQHandler,Default_Handler
  .set TIM3_IRQHandler,Default_Handler
  .set TIM4_IRQHandler,Default_Handler
  .set I2C1_EV_IRQHandler,Default_Handler
  .set I2C1_ER_IRQHandler,Default_Handler
  .set I2C2_EV_IRQHandler,Default_Handler
  .set I2C2_ER_IRQHandler,Default_Handler
  .set SPI1_IRQHandler,Default_Handler
  .set SPI2_IRQHandler,Default_Handler
  .set USART1_IRQHandler,Default_Handler
  .set USART2_IRQHandler,Default_Handler
  .set USART3_IRQHandler,Default_Handler
  .set EXTI15_10_IRQHandler,Default_Handler
  .set RTCAlarm_IRQHandler,Default_Handler
  .set USBWakeUp_IRQHandler,Default_Handler
  .set TIM8_BRK_IRQHandler,Default_Handler
  .set TIM8_UP_IRQHandler,Default_Handler
  .set TIM8_TRG_COM_IRQHandler,Default_Handler
  .set TIM8_CC_IRQHandler,Default_Handler
  .set ADC3_IRQHandler,Default_Handler
  .set FSMC_IRQHandler,Default_Handler
  .set SDIO_IRQHandler,Default_Handler
  .set TIM5_IRQHandler,Default_Handler
  .set SPI3_IRQHandler,Default_Handler
  .set UART4_IRQHandler,Default_Handler
  .set UART5_IRQHandler,Default_Handler
  .set TIM6_IRQHandler,Default_Handler
  .set TIM7_IRQHandler,Default_Handler
  .set DMA2_Channel1_IRQHandler,Default_Handler
  .set DMA2_Channel2_IRQHandler,Default_Handler
  .set DMA2_Channel3_IRQHandler,Default_Handler
  .set DMA2_Channel4_5_IRQHandler,Default_Handler
  .thumb_func
Default_Handler:
  b .

  .extern _estack
  .extern _sidata
  .extern _sdata
  .extern _edata
  .extern _sbss
  .extern _ebss
  .extern SystemInit
  .extern main
