#!/usr/bin/env python3
"""Adds the parts of a platform for sensors to the pack Common: a converter for 60 V supplies, sensors for light and motion, connectors,
Ethernet on SPI, an amplifier, a receiver for remote controls.

  tools/common/add_sensor_parts.py <ctrleda-cli> <gen3d> <kicad-footprints> <kicad-packages3D>

Run repair_parts.py after it: the footprints without a model at KiCad get theirs there.
"""
import copy
import json
import os
import sys

import add_parts
from add_parts import I, IO, O, P, PI, TI, box, write_library

NC = 'no_connect'
ROW = [(f'{n}', f'Pin_{n}', P) for n in range(1, 21)]
JST = 'https://www.jst-mfg.com/product/index.php?series='
add_parts.SYMBOLS = {
    'Regulator_Switching': [
        box('LM5164DDAR', 'U', 'HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias', [(2, 'VIN', PI), None, (3, 'EN/UVLO', I), (4, 'RON', P)], [(8, 'SW', O), (7, 'BST', P), (5, 'FB', I), (6, 'PGOOD', O)], bottom=[(1, 'GND', PI), (9, 'EP', PI)],
            half=6, manufacturer=TI, mpn='LM5164DDAR', description='Synchronous step-down converter 1 A, 6 V to 100 V, FB 1.2 V, constant on-time, SO PowerPAD-8', keywords='buck dcdc step-down wide input 100 v',
            datasheet='https://www.ti.com/lit/ds/symlink/lm5164.pdf')],
    'Inductor': [
        add_parts.like(('Inductor', 'L_4.7uH_SMD,4x4mm'), 'SRN8040TA-470M', 'L_Bourns_SRN8040TA', value='47uH', manufacturer='Bourns', mpn='SRN8040TA-470M', description='Semi-shielded power inductor 47 uH, Isat 2.2 A, Irms 2 A, 0.135 ohm, 8 x 8 x 4 mm',
                       keywords='coil choke', datasheet='https://www.bourns.com/docs/Product-Datasheets/SRN8040TA.pdf')],
    'Fuse': [
        add_parts.like(('Fuse', 'F_1206L005/60NR'), 'F_2920L075/60MR', 'Fuse_2920_7451Metric', value='0.75A 60V', manufacturer='Littelfuse', mpn='2920L075/60MR', description='Resettable fuse 60 V, hold 0.75 A, trip 1.5 A, 2920',
                       keywords='ptc polyfuse polyswitch', datasheet='https://www.littelfuse.com/products/resettable-ptcs/surface-mount/2920l.aspx')],
    'Sensor_Motion': [
        box('LIS3DH', 'U', 'LGA-16_3x3mm_P0.5mm_LayoutBorder3x5y', [(4, 'SCL/SPC', I), (6, 'SDA/SDI', IO), (7, 'SDO/SA0', IO), (8, '~{CS}', I), (16, 'ADC1', I), (15, 'ADC2', I), (13, 'ADC3', I)],
            [(11, 'INT1', O), (9, 'INT2', O), None, None, None, (2, 'NC', NC), (3, 'NC', NC)], [(1, 'VDD_IO', PI), (14, 'VDD', PI)], [(5, 'GND', PI), (10, 'RES', P), (12, 'GND', PI)], half=6, manufacturer='STMicroelectronics', mpn='LIS3DHTR',
            description='Accelerometer, 3 axes, 2 g to 16 g, up to 5.3 kHz, I2C (0x18, 0x19) and SPI, LGA-16', keywords='motion vibration mems', datasheet='https://www.st.com/resource/en/datasheet/lis3dh.pdf')],
    'Sensor_Optical': [
        box('LTR-303ALS-01', 'U', 'Lite-On_LTR-303ALS-01', [(1, 'VDD', PI), (3, 'GND', PI)], [(4, 'SCL', I), (6, 'SDA', IO), (5, 'INT', 'open_collector'), (2, 'NC', NC)], manufacturer='Lite-On', mpn='LTR-303ALS-01',
            description='Ambient light sensor 0.01 lux to 64 klux, I2C (0x29), 2.4 V to 3.6 V', keywords='als illuminance', datasheet='https://optoelectronics.liteon.com/upload/download/DS86-2013-0004/LTR-303ALS-01_DS_V1.pdf')],
    'Module': [
        box('HLK-LD2410C', 'U', 'PinHeader_1x05_P2.54mm_Vertical', [(1, 'TX', O), (2, 'RX', I), (3, 'OUT', O), (5, 'VCC', PI), (4, 'GND', PI)], [], half=6, manufacturer='Hi-Link', mpn='HLK-LD2410C',
            description='Presence radar 24 GHz, UART 256000 baud, 5 V, module 22 x 16 mm soldered on its pins (the footprint is that of the pins)', keywords='mmwave radar human presence', datasheet='https://www.hlktech.net/index.php?id=1095')],
    'Interface_Ethernet': [
        box('CH390H', 'U', 'QFN-32-1EP_5x5mm_P0.5mm_EP3.6x3.6mm_ThermalVias',
            [(17, 'SCS', I), (18, 'SCK', I), (19, 'SDI', I), (20, 'SDO', O), (24, 'INT', O), (27, 'RSTB', I), None, (30, 'XI', I), (31, 'XO', O), None, (11, 'EEDIO', IO), (12, 'EECK', O), (13, 'EECS', O), (14, 'WOL', O)],
            [(6, 'MDITP', IO), (7, 'MDITN', IO), (3, 'MDIRP', IO), (4, 'MDIRN', IO), None, (25, 'LED2ACT', O), (26, 'LED1SPD', O), None, (1, 'VDDK', P), (2, 'RSVD', P), None, (10, 'GPIO1', IO), (23, 'GPIO2', IO), (28, 'GPIO3', IO)],
            [(29, 'AVDD33', PI), (15, 'AVDD33', PI), (21, 'VDDIO', PI)], [(5, 'GND', PI), (32, 'GND', PI), (33, 'EP', PI)], half=8, manufacturer='WCH', mpn='CH390H', description='Ethernet 10/100 Mbit/s, MAC and PHY, SPI, QFN-32. The matching resistors are inside',
            keywords='ethernet controller spi mac phy', datasheet='https://www.wch-ic.com/downloads/CH390DS1_PDF.html')],
    'Power_Protection': [
        box('LM66100DCK', 'U', 'SOT-363-6', [(1, 'VIN', PI), (3, '~{CE}', I)], [(6, 'VOUT', P), (5, 'ST', 'open_collector')], bottom=[(2, 'GND', PI), (4, 'NC', P)], manufacturer=TI, mpn='LM66100DCKR',
            description='Ideal diode 1.5 A, 1.5 V to 5.5 V, 79 mohm, SC-70-6', keywords='ideal diode power switch oring', datasheet='https://www.ti.com/lit/ds/symlink/lm66100.pdf')],
    'Amplifier_Audio': [
        box('MAX98357A', 'U', 'TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm', [(1, 'DIN', I), (16, 'BCLK', I), (14, 'LRCLK', I), (4, '~{SD_MODE}', I), (2, 'GAIN_SLOT', P)], [(9, 'OUTP', O), (10, 'OUTN', O), None, (5, 'NC', NC), (6, 'NC', NC), (12, 'NC', NC), (13, 'NC', NC)],
            [(7, 'VDD', PI), (8, 'VDD', PI)], [(3, 'GND', PI), (11, 'GND', PI), (15, 'GND', PI), (17, 'EP', PI)], half=6, manufacturer='Analog Devices', mpn='MAX98357AETE+T', description='Amplifier 3.2 W, class D, mono, I2S input, 2.5 V to 5.5 V, TQFN-16',
            keywords='i2s dac speaker class d', datasheet='https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf')],
    'Logic': [
        box('74AHCT1G125', 'U', 'SOT-23-5', [(2, 'A', I), (1, '~{OE}', I)], [(4, 'Y', 'tri_state')], [(5, 'VCC', PI)], [(3, 'GND', PI)], half=4, manufacturer=TI, mpn='SN74AHCT1G125DBVR', description='Buffer with TTL inputs, 5 V: shifts 3.3 V to 5 V, SOT-23-5',
            keywords='level shifter buffer', datasheet='https://www.ti.com/lit/ds/symlink/sn74ahct1g125.pdf')],
    'Infrared': [
        box('IRM-H638T', 'U', 'Everlight_IRM-H6xxT', [(4, 'VCC', PI), (1, 'GND', PI), (2, 'GND', PI)], [(3, 'OUT', O)], half=4, manufacturer='Everlight', mpn='IRM-H638T/TR2', description='Receiver for infrared remote controls, 38 kHz, 2.7 V to 5.5 V',
            keywords='ir remote control receiver', datasheet='https://en.everlight.com/wp-content/plugins/ItemRelationship/product_files/pdf/DMO-0000004-IRM-H6XX-TR2_Series_Datasheet_V4.pdf')],
    'Connector': [
        box('S2B-PH-K-S', 'J', 'JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal', ROW[:2], [], half=2, manufacturer='JST', mpn='S2B-PH-K-S', description='Connector JST PH, 2 contacts, 2 mm, lying, through-hole', keywords='wire to board', datasheet=JST + '199'),
        box('SM04B-SRSS-TB(LF)(SN)', 'J', 'JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal', [*ROW[:4], ('MP', 'MP', P)], [], half=2, manufacturer='JST', mpn='SM04B-SRSS-TB(LF)(SN)', description='Connector JST SH, 4 contacts, 1 mm, lying (Qwiic, STEMMA QT)',
            keywords='qwiic stemma i2c', datasheet=JST + '231'),
        box('S4B-PH-K-S', 'J', 'JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal', ROW[:4], [], half=2, manufacturer='JST', mpn='S4B-PH-K-S', description='Connector JST PH, 4 contacts, 2 mm, lying, through-hole', keywords='wire to board', datasheet=JST + '199')],
    'Connector_PinHeader': [
        box('Conn_02x10_Socket_H5.0', 'J', 'PinSocket_2x10_P2.54mm_Vertical_H5.0', ROW[0::2], ROW[1::2], half=3, description='Low socket 2x10, 2.54 mm, 5 mm high, odd and even numbers', keywords='connector socket header')],
}
SOCKET = 'Connector_PinSocket_2.54mm/PinSocket_'
add_parts.FOOTPRINTS = {
    'Sensor_Motion': [('Package_LGA/LGA-16_3x3mm_P0.5mm_LayoutBorder3x5y', None)],
    'Connector': [('Connector_JST/JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal', None), ('Connector_JST/JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal', None), ('Connector_JST/JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal', None)],
    'Connector_PinHeader': [(SOCKET + '2x10_P2.54mm_Vertical', None), ('Connector_PinHeader_2.54mm/PinHeader_1x05_P2.54mm_Vertical', None)],
}
add_parts.MODELS, add_parts.PIN_TYPES = {}, {}


def low_socket():
    """The low socket has the holes of the usual one; its shape is made by repair_parts.py."""
    path = os.path.join(add_parts.PACK, 'Connector_PinHeader.ctrllib')
    with open(path, encoding='utf-8') as file: lib = json.load(file)
    usual = next(f for f in lib['footprints'] if f['name'] == 'PinSocket_2x10_P2.54mm_Vertical')
    low = copy.deepcopy(usual); low['name'] += '_H5.0'
    lib['footprints'] = sorted([f for f in lib['footprints'] if f['name'] != low['name']] + [low], key=lambda f: f['name'])
    write_library(lib, path)


if __name__ == '__main__':
    failed = add_parts.main()
    if not failed: low_socket()
    sys.exit(failed)
