/* usbser.h - Chess 47: the USB serial port for the game protocol (moves, newgame, ...) and the main loop:
 * src/sercon.c, on DMCP5's serial console (DMCP5 3.58 and later), channel 2. GPL-3.0-or-later. */
#ifndef CHESS47_USBSER_H
#define CHESS47_USBSER_H
#include <stdint.h>

/* what DMCP sends besides our lines (SETUP > USB serial console); bit i = SERIO_SEND_LCD, _KEYS, _PRINTF, _IR */
#define USBSER_LCD    1
#define USBSER_KEYS   2
#define USBSER_PRINTF 4
#define USBSER_IR     8

int  usbser_start(const char *product);   /* 0 ok, -1 the firmware refused the console */
void usbser_stop(void);
int  usbser_active(void);
int  usbser_connected(void);              /* the PC has the port open (DTR) */
int  usbser_mounted(void);                /* the PC has enumerated the device */
void usbser_set_streams(int bits);        /* USBSER_*: applied now if the console is on, else at usbser_start */
int  usbser_streams(void);
void usbser_task(void);                   /* call often (a long search): our lines out */
int  usbser_write(const void *p, int n);  /* whole lines go out on channel 2 (at most 128 bytes a call) */
int  usbser_puts(const char *s);
int  usbser_read(void *p, int max);       /* what the PC sent: up to max bytes, 0 if none */
/* instead of sys_sleep() while the port is on: wakes every 100 ms for the PC's lines */
void usbser_idle(uint32_t ms);
const char *usbser_product(void);
#endif
