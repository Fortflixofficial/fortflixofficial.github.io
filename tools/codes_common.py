import base64, re
def key(live): return ('FFIO'+(live or '')).encode()
def enc(code, live): k=key(live); b=code.encode(); return base64.b64encode(bytes(c^k[i%len(k)] for i,c in enumerate(b))).decode()
def dec(x, live): k=key(live); b=base64.b64decode(x); return bytes(c^k[i%len(k)] for i,c in enumerate(b)).decode()
def group(r):
    l=r.lower()
    if 'rainbow' in l: return 'Rainbow Raider Set'
    if 'combo' in l or 'extra loot' in l: return 'Extra Loot & Combos'
    if 'chest' in l: return 'Chest Treasure Boosts'
    if 'battle bucks' in l and ('double' in l or 'triple' in l or 'next match' in l): return 'Battle Bucks Boosts'
    if re.search(r'\bxp\b',l): return 'XP Boosts'
    if 'battle bucks' in l: return 'Battle Bucks'
    if 'voucher' in l: return 'Vouchers'
    if 'wrap' in l: return 'Wraps'
    return 'Other Rewards'
ORDER=['XP Boosts','Chest Treasure Boosts','Extra Loot & Combos','Battle Bucks Boosts','Battle Bucks','Vouchers','Wraps','Rainbow Raider Set','Other Rewards']
