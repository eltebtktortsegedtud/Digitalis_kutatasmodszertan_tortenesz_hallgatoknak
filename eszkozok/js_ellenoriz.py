#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A fejezetekbe ágyazott <script> blokkok szintaktikai ellenőrzése.
A MATARKA-gyakorlót egy magyar idézőjel-pár törte el (a záró jel egyenes " volt,
ami lezárta a JS-sztringet), és ez csak a böngészőben derült ki. Ez a szkript
buildelés előtt elkapja az ilyet."""
import re, glob, subprocess, sys, tempfile, os

hiba = 0
for f in sorted(glob.glob('*.Rmd')):
    s = open(f, encoding='utf-8').read()
    for k, m in enumerate(re.finditer(r'<script>(.*?)</script>', s, re.S)):
        with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False,
                                         encoding='utf-8') as t:
            t.write(m.group(1)); nev = t.name
        r = subprocess.run(['node', '--check', nev], capture_output=True, text=True)
        os.unlink(nev)
        if r.returncode:
            hiba += 1
            print('HIBA  %s script#%d' % (f, k + 1))
            print('   ' + r.stderr.strip().split('\n')[2][:200])
        else:
            print('OK    %s script#%d (%d karakter)' % (f, k + 1, len(m.group(1))))

print('%d hibás script' % hiba)
sys.exit(1 if hiba else 0)
