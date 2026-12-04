# Long Tail Hackathon — LP Position Planner (aktif build)

## Status 4 Des 2026
- API key Analyst plan [REDACTED] -> /home/agentuser/long-tail/.env (chmod 600), access ends 31 Des 2026
- Base URL pro-api.coingecko.com/api/v3, header x-cg-pro-api-key, on-chain endpoints VERIFIED (pools/trending/dexes 200 OK)
- Core CLI: lp_planner_v2.py (jalan, real data Solana — Raydium/Orca/Meteora/PumpSwap/Pancakeswap)
- Web dashboard: app.py + .venv (flask 3.1.3), http://localhost:5000 — VERIFIED 200, screenshot /home/agentuser/lp_planner_dashboard.png
- API endpoint /api/pools: rows=34, comparisons=3 (SOL/USDC multi-DEX)

## Fitur sudah jalan
- Fee APR dari volume h24 x fee tier (pool-name tier > per-DEX default; Raydium .25% Orca .30% Meteora .15%)
- IL konstant-product 2*sqrt(r)/(1+r)-1: kolom IL real (price change h24) + skenario +20%
- Same-pair comparison antar DEX (best fee APR ditandai)
- Filter sanity: TVL < $10k dibuang (fee APR memecong nonsense)

## TODO next
1. README end-to-end (runs from README requirement) + install script
2. Demo video script 3 menit (wajib? cek submission rules)
3. Submit ke Superteam track Trading & Financial Markets sebelum 15 Des
4. Progress post X tag @coingecko_api @superteam
5. Deployment publik (opsional: deploy dashboard biar juri bisa buka langsung)

## Link resmi
- Hackathon: superteam.fun/earn/hackathon/long-tail
- Klaim Analyst: tally.so/r/4arjxO (DONE)
- Track kita: listing/long-tail-trading-and-financial-markets-with-coingecko-data
- Results: 22 Des 2026. Prize $25K USDC + API plans; Track1 cash $3K/$2K/$1.25K
