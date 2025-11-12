# Guia de Teste - Sistema de Crowdfunding Cartesi

## 📋 Pré-requisitos

- Cartesi CLI instalado ✓
- Node.js e pnpm instalados
- Metamask configurado
- Docker rodando

## 🚀 Passo 1: Buildar e Rodar o Backend

No diretório `/rollups/challenge/`:

```bash
# Build da imagem Cartesi
cartesi build

# Rodar o ambiente de desenvolvimento
cartesi run
```

Isso irá:
- Buildar a imagem Docker RISC-V
- Iniciar o Cartesi node em `http://127.0.0.1:6751`
- Iniciar o Anvil (blockchain local) acessível via `http://127.0.0.1:6751/anvil`
- Rollup HTTP server em `http://127.0.0.1:5004`

## 🎨 Passo 2: Rodar o Frontend

No diretório `/frontend/`:

```bash
# Instalar dependências
pnpm i

# Rodar em modo desenvolvimento
pnpm dev --port 3000
```

Acessar: http://localhost:3000

## 🔧 Passo 3: Configurar Metamask

1. **Adicionar rede local Cartesi:**
   - Network Name: `Cartesi Local`
   - RPC URL: `http://127.0.0.1:6751/anvil`
   - Chain ID: `31337` (padrão Anvil)
   - Currency Symbol: `ETH`

2. **Importar conta de teste do Anvil:**
   - Private Key: `0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80`
   - (Conta #0 padrão do Anvil com fundos)

## 🧪 Passo 4: Testar o Fluxo Completo

### 4.1 Criar uma Campanha

**No Frontend - Seção "Input":**

1. Input: `{"action": "create", "name": "Projeto XYZ", "target": 5000}`
2. Deixar "Raw Hex" **desmarcado**
3. Clicar em **Send**
4. Confirmar transação no Metamask

**Verificar criação:**
- Na seção **Reports**, você verá mensagens de processamento
- Ou use **Inspect** (próximo passo) para confirmar

### 4.2 Consultar Campanhas (Inspect State)

**No Frontend - Seção "Inspect":**

**Listar todas as campanhas:**
```
list
```

**Ver detalhes da campanha 1:**
```
campaign/1
```

Você verá o JSON com:
```json
{
  "id": 1,
  "name": "Projeto XYZ",
  "creator": "0xf39fd6e51aad88f6f4ce6ab8827279cfffb92266",
  "target": 5000,
  "raised": 0,
  "token_address": null,
  "status": "active",
  "contributors": {}
}
```

### 4.3 Contribuir para uma Campanha

#### **Via Cartesi CLI (Recomendado!) ✨**

```bash
cartesi send erc20
```

O CLI vai te guiar interativamente:
1. **RPC URL**: `http://127.0.0.1:6751/anvil`
2. **Mnemonic/Private Key**: Use a conta de teste Anvil
   - Private Key: `0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80`
3. **Token Address**: (deixe vazio ou pressione Enter - o CLI cria um token de teste automaticamente!)
4. **Application Address**: `0xa966c86F18D463C90DA64940053B411Be671E77E`
5. **Amount**: `3000` (quantidade de tokens)
6. **Extra Data** (hexadecimal): Cole o JSON com campaign_id:
   ```
   {"campaign_id": 1}
   ```

**O CLI fará automaticamente:**
- 🪙 Deploya um token ERC20 de teste (se não especificou um)
- 🎁 Mint tokens para sua conta
- ✅ Approve do ERC20Portal
- ✅ Deposit com extra data incluindo o campaign_id

#### **Via Frontend (Opcional) 🎨**

Se preferir usar a interface gráfica, há uma seção **"Deposit ERC20 (Crowdfunding)"**:

1. **Token Address**: Cole o endereço do token (pode usar o que o CLI deployou)
2. **Campaign ID**: `1`
3. **Amount**: `3000`
4. Clique em **"Depositar Tokens"**
5. Confirme 2 transações no Metamask

## 📊 Passo 5: Verificar Resultados

### Ver Notices (Outputs)

**No Frontend - Seção "Outputs":**

Você verá:
- ✅ Campanha criada
- ✅ Contribuições recebidas
- ✅ Campanha completada (se target atingido)

### Ver Vouchers

Quando a campanha atingir o target:
- Um **voucher** será criado automaticamente
- O voucher transfere todos os tokens para o criador da campanha
- Para executar o voucher, a época precisa ser finalizada

**Finalizar época (avançar tempo):**
```bash
curl -H "Content-Type: application/json" http://localhost:8545 -d '{"id":1337,"jsonrpc":"2.0","method":"anvil_mine","params":[7200]}'
```

Depois execute o voucher na seção **Outputs** do frontend.

## 🐛 Troubleshooting

### Backend não inicia
```bash
cd /Users/lyo.quintao/development/rollups-workshop/rollups/challenge
cartesi clean
cartesi build
```

### Frontend não conecta
- Verifique se Metamask está na rede correta (Cartesi Local - Chain ID 31337)
- Verifique se o Cartesi node está rodando (`cartesi run`)
- Verifique se o Node Address está: `http://127.0.0.1:6751`

### Transação rejeitada
- Certifique-se de ter ETH na conta (importar conta Anvil)
- Verifique se o App Address está correto no frontend

## 📝 Queries Disponíveis

### Inspect State

| Query | Descrição | Exemplo |
|-------|-----------|---------|
| `list` ou vazio | Lista todas as campanhas | `list` |
| `campaign/{id}` | Detalhes de uma campanha | `campaign/1` |

### Inputs (Advance State)

```json
{"action": "create", "name": "Nome da Campanha", "target": 1000}
```

### ERC20 Deposits

Extra data no deposit:
```json
{"campaign_id": 1}
```

## 🎯 Fluxo Completo de Teste (Passo a Passo)

Aqui está um exemplo completo de teste do sistema:

### Cenário: Alice quer arrecadar 5000 tokens para seu projeto

**1. Alice cria a campanha:**
```
Input no frontend: {"action": "create", "name": "Projeto Alice", "target": 5000}
```
→ Retorna: Campaign ID = 1

**2. Bob contribui com 2000 tokens:**
```bash
cartesi send erc20
# RPC URL: http://127.0.0.1:6751/anvil
# Private Key: 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80
# Token: (pressione Enter - CLI cria automaticamente)
# App: 0xa966c86F18D463C90DA64940053B411Be671E77E
# Amount: 2000
# Extra Data: {"campaign_id": 1}
```
→ CLI deploya token, faz mint, approve e deposit automaticamente!

**3. Verificar status:**
```
Inspect: campaign/1
```
Retorna:
```json
{
  "id": 1,
  "name": "Projeto Alice",
  "raised": 2000,
  "target": 5000,
  "status": "active"
}
```

**4. Carol contribui com 3000 tokens:**
```bash
cartesi send erc20
# ... mesmos passos, amount: 3000
# Extra Data: {"campaign_id": 1}
```

**5. Sistema detecta target atingido:**
- ✅ Total arrecadado: 5000 tokens
- ✅ Voucher criado automaticamente
- ✅ Campanha marcada como "completed"

**6. Executar voucher (transferir fundos para Alice):**
- Avançar tempo: `curl -H "Content-Type: application/json" http://localhost:8545 -d '{"id":1337,"jsonrpc":"2.0","method":"anvil_mine","params":[7200]}'`
- No frontend, seção **Outputs**, executar o voucher
- Alice recebe 5000 tokens!

**7. Verificar resultado final:**
```
Inspect: campaign/1
```
Retorna:
```json
{
  "id": 1,
  "status": "completed",
  "raised": 5000,
  "target": 5000,
  "contributors": {
    "0xbob...": 2000,
    "0xcarol...": 3000
  }
}
```

## ✨ Funcionalidades Implementadas

✅ **Criar campanhas** via Input JSON
✅ **Contribuir** via deposit ERC20 com extra data
✅ **Consultar** campanhas via Inspect
✅ **Voucher automático** quando target é atingido
✅ **Tracking de contribuidores**
✅ **Validações** completas (target, status, token type)
✅ **Frontend integrado** com componente de deposit

## 📚 Próximos Passos

Sugestões de melhorias:
- [ ] Adicionar deadline para campanhas
- [ ] Implementar refund se não atingir target
- [ ] Permitir cancelamento de campanha pelo criador
- [ ] Dashboard com estatísticas
- [ ] Suporte a múltiplos tokens por campanha
