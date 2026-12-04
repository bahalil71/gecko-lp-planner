#!/usr/bin/env python3
"""
Gecko LP Planner v2 - LP Position Planner & IL Dashboard for Solana DEXes
Long Tail Hackathon (Coingecko API x Superteam) - Trading & Financial Markets track

Core math (all from real Coingecko onchain data):
- Volume h24: pool attributes.volume_usd.h24
- Fee rate: pool-name tier (e.g. "0.01%") overrides; else per-DEX defaults
  (Raydium AMM 0.25%, Orca Whirlpool 0.30%, Meteora 0.15%, CLMM 0.25%) - documented in README
- Impermanent loss (constant-product floor): IL = 2*sqrt(r)/(1+r) - 1
"""
import os, json, math, re, argparse, urllib.request
from collections import defaultdict

_env = open(os.path.join(os.path.dirname(__file__), '.env')).read()
KEY = dict(line.split('=',1) for line in _env.strip().splitlines())['COINGECKO_API_KEY']
BASE = 'https://pro-api.coingecko.com/api/v3'

DEFAULT_FEE = {'raydium':0.0025,'raydium-clmm':0.0025,'orca':0.0030,'meteora':0.0015,
 'meteora-dlmm':0.0015,'pancakeswap-v3-solana':0.0025,'fluxbeam':0.0030,'crema':0.0025}

def api(path, params=''):
    url = f'{BASE}{path}'
    if params: url += f'?{params}'
    req = urllib.request.Request(url, headers={'x-cg-pro-api-key':KEY,'Accept':'application/json'})
    with urllib.request.urlopen(req, timeout=30) as f:
        return json.load(f)

def fetch_pools(network='solana', dex=None, page=1):
    p = f'page={page}&include=dex,base_token,quote_token'
    if dex: p += f'&dex={dex}'
    return api(f'/onchain/networks/{network}/pools', p)

def fee_rate(dex_id, name):
    m = re.search(r'(\d+\.?\d*)%', name or '')
    if m: return float(m.group(1))/100
    return DEFAULT_FEE.get(dex_id, 0.0025)

def analyze_pool(pool, included):
    a = pool['attributes']
    dex_name, dex_id = '?', '?'
    inc_map = {inc['id']: inc for inc in included}
    rel = pool.get('relationships', {})
    try:
        d = rel.get('dex',{}).get('data',{})
        if d:
            x = inc_map.get(d.get('id'))
            if x: dex_name, dex_id = x['attributes'].get('name','?'), x['id']
    except Exception: pass
    name = a.get('name') or '?'
    reserve = float(a.get('reserve_in_usd') or 0)
    vol = float((a.get('volume_usd') or {}).get('h24') or 0)
    fr = fee_rate(dex_id, name)
    fee24 = vol * fr
    fee_apr = (fee24/reserve*365*100) if reserve>0 else 0
    pc = (a.get('price_change_percentage') or {}).get('h24')
    toks = []
    for k in ('base_token','quote_token'):
        try:
            t = rel.get(k,{}).get('data',{})
            x = inc_map.get(t.get('id'))
            toks.append(x['attributes'].get('symbol') or x['attributes'].get('name','?'))
        except Exception: toks.append('?')
    return {'name':name,'pair':'/'.join(sorted(toks)),'dex':dex_name,'dex_id':dex_id,
            'address':a.get('address'),'tvl':reserve,'vol24':vol,'fee_rate':fr,'fee24':fee24,
            'fee_apr':round(fee_apr,2),'price_change_24h':float(pc or 0)}

def il(price_ratio):
    return 2*math.sqrt(price_ratio)/(1+price_ratio) - 1

def scenario(apr, move_pct):
    ilp = il(1+move_pct/100)*100
    return {'il_pct':round(ilp,2),'net_apr':round(apr+ilp,2)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dex'); ap.add_argument('--pages', type=int, default=2)
    ap.add_argument('--top', type=int, default=12); ap.add_argument('--scenario', type=float, default=20)
    args = ap.parse_args()
    pools, included = [], []
    for pg in range(1, args.pages+1):
        d = fetch_pools(dex=args.dex, page=pg)
        pools += d.get('data',[]); included += d.get('included',[])
    rows = [analyze_pool(p, included) for p in pools]
    # sanity: exclude dust pools (TVL < 10k) - fee APR meaningless there
    rows = [r for r in rows if r['tvl'] >= 10_000 and r['vol24'] > 0]
    # IL pakai price change h24 REAL dari pool masing-masing untuk kolom IL@real
    for r in rows:
        r['il_real'] = scenario(r['fee_apr'], r['price_change_24h'])
    rows.sort(key=lambda x: -(x['fee_apr']*math.log(max(x['tvl'],1))))
    print(f"{'POOL':28s} {'DEX':20s} {'TVL$':>12s} {'VOL24$':>13s} {'FEE%':>6s} {'FEE APR%':>9s} {'IL@+{:.0f}%':>11s} {'NET APR%':>9s}".format(args.scenario))
    for r in rows[:args.top]:
        sc = scenario(r['fee_apr'], args.scenario)
        print(f"{r['name'][:27]:28s} {r['dex'][:19]:20s} {r['tvl']:>12,.0f} {r['vol24']:>13,.0f} {r['fee_rate']*100:>5.2f} {r['fee_apr']:>9.1f} {sc['il_pct']:>10.1f} {r['il_real']['net_apr']:>8.1f}")
    print('\n=== SAME-PAIR COMPARISON: where to provide liquidity? ===')
    groups = defaultdict(list)
    for r in rows: groups[r['pair']].append(r)
    shown = 0
    for pair, lst in sorted(groups.items(), key=lambda kv: -max(x['tvl'] for x in kv[1])):
        if len(lst)<2 or max(x['tvl'] for x in lst)<100_000: continue
        best = max(lst, key=lambda x: x['fee_apr'])
        print(f'\n{pair}:')
        for x in lst[:4]:
            flag = '  <-- best fee APR' if x is best else ''
            print(f"  {x['dex'][:24]:24s} TVL {x['tvl']:>12,.0f}  vol24 {x['vol24']:>13,.0f}  feeAPR {x['fee_apr']:>6.1f}%{flag}")
        shown += 1
        if shown>=6: break

if __name__=='__main__':
    main()
