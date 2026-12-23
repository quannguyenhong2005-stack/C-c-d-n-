#!/usr/bin/env python3
"""Read-only consistency checks for the delivered project; no Gowin required."""
from pathlib import Path
import xml.etree.ElementTree as ET
import tempfile,subprocess,sys,json,hashlib,struct
p=Path(__file__).resolve().parent
soc=(p/'src/soc_top.v').read_text()
if soc.index('wire        data_fault;')>soc.index('.d_fault(data_fault)') or 'assign data_fault=' not in soc:
    raise SystemExit('data_fault must be declared before its instance connection and explicitly assigned')
print('PASS data_fault explicit declaration/assignment')
for f in sorted(p.rglob('*.gprj')):
    root=ET.parse(f).getroot()
    device=root.find('Device')
    if device is None or device.attrib.get('name')!='GW2AR-18C' or device.text.strip()!='gw2ar18c-000' or device.attrib.get('pn')!='GW2AR-LV18QN88C8/I7':
        raise SystemExit('Incorrect Tang Nano 20K device/revision: '+str(f))
    for entry in root.findall('.//File'):
        target=f.parent/entry.attrib['path']
        if not target.is_file(): raise SystemExit(f'Missing project source: {target}')
    print('PASS project references:',f.relative_to(p))
# Complete physical constraints: no auto-assigned extension pins.
import re
cst=(p/'src/tang_nano_20k.cst').read_text()
pairs=re.findall(r'^\s*IO_LOC\s+"([^\"]+)"\s+(\d+)\s*;',cst,re.M)
expected={'clk':4,'uart_tx':69,'uart_rx':70,'btn_rst':88,'btn_key':87,
 'i2c_scl':73,'i2c_sda':74,'rtc_scl':75,'rtc_sda':76,
 'dht_data':72,'rain_in':77,'buzzer':86,'led_temp':30,'led_humidity':31,'led_rain':42,
 'tft_sck':27,'tft_mosi':28,'tft_cs_n':25,'tft_dc':26,'tft_reset_n':29}
expected.update({f'led[{i}]':15+i for i in range(6)})
actual={n:int(v) for n,v in pairs}
if actual!=expected or len(pairs)!=len(expected) or len(set(actual.values()))!=len(actual):
 raise SystemExit('Missing/duplicate/incorrect pin constraint')
print('PASS complete unique physical pin constraints')
with tempfile.TemporaryDirectory() as d:
    for stem in ['firmware','firmware_sim','bootloader']:
        target=Path(d)/(stem+'.hex')
        subprocess.run([sys.executable,str(p/'firmware/elf_to_hex.py'),str(p/'firmware'/(stem+'.elf')),str(target)],check=True)
        if target.read_bytes()!=(p/'firmware'/(stem+'.hex')).read_bytes(): raise SystemExit('ELF/HEX mismatch: '+stem)
        words=target.read_text().split()
        if len(words)!=4096: raise SystemExit('Expected fixed 4096-word image')
        print('PASS ELF/HEX:',stem)
for stem in ['app', 'app_sim']:
    elf=(p/'firmware'/(stem+'.elf')).read_bytes()
    binary=(p/'firmware'/(stem+'.bin')).read_bytes()
    if elf[:6] != b'\x7fELF\x01\x01':
        raise SystemExit('Expected ELF32 little endian')
    header=struct.unpack_from('<16sHHIIIIIHHHHHH',elf)
    if header[2] != 243 or header[4] != 0x1000 or not 4 <= len(binary) <= 0x2800 or len(binary)%4:
        raise SystemExit('Invalid application image: '+stem)
    expected=bytearray(len(binary))
    for index in range(header[10]):
        t,off,va,pa,fs,ms,flags,align=struct.unpack_from('<IIIIIIII',elf,header[5]+index*header[9])
        if t!=1 or fs==0:
            continue
        if pa < 0x1000 or pa+fs > 0x1000+len(binary):
            raise SystemExit('Application segment does not fit raw image')
        expected[pa-0x1000:pa-0x1000+fs]=elf[off:off+fs]
    if binary!=expected:
        raise SystemExit('ELF/BIN mismatch: '+stem)
    print('PASS ELF/BIN:',stem)
real=(p/'firmware/firmware.hex').read_bytes()
for f in [p/'src/firmware.hex',p/'firmware.hex']:
    if f.read_bytes()!=real: raise SystemExit('Stale copy: '+str(f))
print('PASS firmware copies')
if (p/'sim/test_results.json').exists():
    result=json.loads((p/'sim/test_results.json').read_text())
    optional_diags=sum((p/'diagnostics'/name/(name+'.gprj')).is_file() for name in ('UART_TEST','SENSOR_TEST'))
    if len(result['tests'])!=30+optional_diags or any(x['result']!='PASS' for x in result['tests']): raise SystemExit('Incomplete test results')
    print(f"PASS stored RTL tests: {len(result['tests'])}; no hardware result implied")
else: print('INFO no full simulation result yet; run sim/run_tests.py')
if (p/'SOURCE_SHA256.json').exists():
    manifest=json.loads((p/'SOURCE_SHA256.json').read_text())
    for name,digest in manifest.items():
        if hashlib.sha256((p/name).read_bytes()).hexdigest()!=digest: raise SystemExit('Source changed since packaged: '+name)
    print('PASS packaged source hashes')
print('PASS consistency checks; timing and real board acceptance are separate.')
