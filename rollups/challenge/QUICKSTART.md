# 🚀 Quickstart - Sistema de Crowdfunding

## Iniciar em 3 passos:

### 1️⃣ Backend (Terminal 1)
```bash
cd /Users/lyo.quintao/development/rollups-workshop/rollups/challenge
cartesi build && cartesi run
```

### 2️⃣ Frontend (Terminal 2)
```bash
cd /Users/lyo.quintao/development/rollups-workshop/frontend
pnpm i
pnpm dev --port 3000
```

### 3️⃣ Testar
Abra http://localhost:3000

**Criar campanha:**
```json
{"action": "create", "name": "Minha Campanha", "target": 5000}
```

**Contribuir:**
```bash
cartesi send erc20
# RPC: http://127.0.0.1:6751/anvil
# Token: (Enter - CLI cria automaticamente)
# App: 0xa966c86F18D463C90DA64940053B411Be671E77E
# Amount: 3000
# Extra Data: {"campaign_id": 1}
```
CLI faz tudo: deploya token, mint, approve e deposit!

**Consultar:**
```
list
campaign/1
```

## 📖 Documentação Completa
Veja `TESTING_GUIDE.md` para instruções detalhadas!
