#!/usr/bin/env python3
"""Read-only check of a local Gowin build: python validate_build.py impl."""
import re,sys
from pathlib import Path
from html import unescape
root=Path(sys.argv[1] if len(sys.argv)>1 else 'impl')
files=sorted(root.rglob('*.vg'))
if not files: raise SystemExit('ERROR: no .vg files found; run Synthesize first.')
bad=False
commands=sorted(root.rglob('cmd.do'))
if not commands:
 print('ERROR: no cmd.do found; cannot verify the actual P&R target');bad=True
for f in commands:
 command=f.read_text(errors='replace')
 match=re.search(r'^\s*-p\s+(\S+)',command,re.M)
 target=match[1] if match else '(missing)'
 print(f'{f}: P&R target = {target}')
 if not re.fullmatch(r'GW2AR-18C(?:-.+)?',target):
  print('ERROR: expected GW2AR-18C, not GW2AR-18');bad=True
for f in files:
 net=f.read_text(errors='replace')
 n=len(re.findall(r'^\s*pROM(?:X9)?\s+\S+\s*\(',net,re.M))
 print(f'{f.name}: pROM instances = {n}')
 if n: bad=True
 native=len(re.findall(r'^\s*SDPB\s+\S+\s*\(',net,re.M))
 widths=re.findall(r'\.BIT_WIDTH_[01]\s*=\s*(\d+)\s*;',net)
 print(f'{f.name}: SDPB instances = {native}; widths = {sorted(set(widths))}')
 if native!=8 or len(widths)!=16 or any(x!='8' for x in widths):
  print('ERROR: expected exactly eight native SDPB blocks, all read/write widths 8');bad=True
for f in sorted(root.rglob('*.log')):
 raw=f.read_text(errors='replace')
 for line in raw.splitlines():
  if 'does not have a driver' in line or 'already implicitly declared' in line or re.search(r'\bERROR\s*\(',line):
   print(f'{f.name}: ERROR {line.strip()}');bad=True
reports=sorted(root.rglob('*_tr_content.html'))
if not reports:
 print('ERROR: no timing content reports found; run Place & Route.');bad=True
for f in reports:
 raw=f.read_text(errors='replace')
 text=unescape(re.sub('<[^>]+>',' ',raw));text=' '.join(text.split())
 for name in ['clk27','sys13m5']:
  if name not in text:
   print(f'{f.name}: ERROR {name} clock missing');bad=True
 for kind in ['Setup','Hold']:
  m=re.search('Numbers of '+kind+r' Violated Endpoints\s+(\d+)',text)
  if m:
   print(f'{f.name}: {kind} violations = {m[1]}')
   if int(m[1]):bad=True
  else:
   print(f'{f.name}: ERROR missing {kind} violation count');bad=True
print('FAIL: inspect the errors above.' if bad else 'PASS: available netlist/timing reports checked; verify report freshness, full constraints and board operation separately.')
raise SystemExit(int(bad))
