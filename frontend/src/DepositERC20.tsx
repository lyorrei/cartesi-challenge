import React, { useState, useEffect } from "react";
import { toHex, parseUnits } from "viem";
import { getWalletClient } from "./utils/chain";
import { INodeComponentProps } from "./utils/models";

// ERC20 ABI minimal para approve
const ERC20_ABI = [
  {
    name: "approve",
    type: "function",
    stateMutability: "nonpayable",
    inputs: [
      { name: "spender", type: "address" },
      { name: "amount", type: "uint256" },
    ],
    outputs: [{ type: "bool" }],
  },
  {
    name: "balanceOf",
    type: "function",
    stateMutability: "view",
    inputs: [{ name: "account", type: "address" }],
    outputs: [{ type: "uint256" }],
  },
  {
    name: "decimals",
    type: "function",
    stateMutability: "view",
    inputs: [],
    outputs: [{ type: "uint8" }],
  },
] as const;

// ERC20Portal address (from dapp.py)
const ERC20_PORTAL_ADDRESS = "0xc700D6aDd016eECd59d989C028214Eaa0fCC0051";

export const DepositERC20: React.FC<INodeComponentProps> = (props) => {
  const [chainId, setChainId] = useState<number>();
  const [tokenAddress, setTokenAddress] = useState<string>("");
  const [amount, setAmount] = useState<string>("");
  const [campaignId, setCampaignId] = useState<string>("");
  const [status, setStatus] = useState<string>("");
  const [isProcessing, setIsProcessing] = useState<boolean>(false);

  useEffect(() => {
    if (!props.chain) {
      return;
    }
    setChainId(props.chain);
  }, [props.chain]);

  const depositERC20 = async () => {
    if (!chainId || !props.appAddress || !tokenAddress || !amount || !campaignId) {
      setStatus("❌ Por favor, preencha todos os campos");
      return;
    }

    setIsProcessing(true);
    setStatus("🔄 Processando...");

    try {
      const walletClient = await getWalletClient(chainId);
      if (!walletClient) {
        setStatus("❌ Erro: Wallet client não disponível");
        setIsProcessing(false);
        return;
      }

      const [address] = await walletClient.getAddresses();
      if (!address) {
        setStatus("❌ Erro: Nenhuma conta conectada");
        setIsProcessing(false);
        return;
      }

      // Parse amount (assuming 18 decimals, adjust if needed)
      const amountBigInt = parseUnits(amount, 18);

      // Step 1: Approve ERC20Portal to spend tokens
      setStatus("🔄 Passo 1/3: Aprovando tokens...");

      const approveHash = await walletClient.writeContract({
        address: tokenAddress as `0x${string}`,
        abi: ERC20_ABI,
        functionName: "approve",
        args: [ERC20_PORTAL_ADDRESS as `0x${string}`, amountBigInt],
        account: address,
      });

      setStatus(`🔄 Passo 2/3: Aguardando confirmação de approve... (${approveHash.slice(0, 10)}...)`);

      // Wait for approval
      await new Promise(resolve => setTimeout(resolve, 2000));

      // Step 2: Prepare extra data with campaign_id
      const extraData = toHex(JSON.stringify({ campaign_id: parseInt(campaignId) }));

      // Step 3: Deposit ERC20
      setStatus("🔄 Passo 3/3: Depositando tokens...");

      const depositHash = await walletClient.depositERC20Tokens({
        token: tokenAddress as `0x${string}`,
        application: props.appAddress,
        amount: amountBigInt,
        execLayerData: extraData as `0x${string}`,
        account: address,
      });

      setStatus(`✅ Depósito realizado com sucesso! Hash: ${depositHash.slice(0, 20)}...`);

      // Clear form
      setAmount("");
      setCampaignId("");

    } catch (error) {
      console.error("Erro ao depositar:", error);
      const errorMessage = error instanceof Error ? error.message : String(error);
      setStatus(`❌ Erro: ${errorMessage}`);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div style={{ border: "1px solid #ccc", padding: "15px", borderRadius: "5px", marginBottom: "20px" }}>
      <h3>💰 Contribuir para Campanha (ERC20 Deposit)</h3>

      <div style={{ marginBottom: "10px" }}>
        <label>
          <strong>Token Address (ERC20):</strong>
          <br />
          <input
            type="text"
            value={tokenAddress}
            onChange={(e) => setTokenAddress(e.target.value)}
            placeholder="0x..."
            style={{ width: "400px", padding: "5px" }}
            disabled={isProcessing}
          />
        </label>
      </div>

      <div style={{ marginBottom: "10px" }}>
        <label>
          <strong>Campaign ID:</strong>
          <br />
          <input
            type="number"
            value={campaignId}
            onChange={(e) => setCampaignId(e.target.value)}
            placeholder="1"
            style={{ width: "150px", padding: "5px" }}
            disabled={isProcessing}
          />
        </label>
      </div>

      <div style={{ marginBottom: "10px" }}>
        <label>
          <strong>Amount (tokens):</strong>
          <br />
          <input
            type="text"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            placeholder="1000"
            style={{ width: "150px", padding: "5px" }}
            disabled={isProcessing}
          />
          <small style={{ marginLeft: "10px", color: "#666" }}>
            (será convertido para wei com 18 decimais)
          </small>
        </label>
      </div>

      <button
        onClick={depositERC20}
        disabled={!chainId || isProcessing}
        style={{
          padding: "10px 20px",
          backgroundColor: isProcessing ? "#ccc" : "#4CAF50",
          color: "white",
          border: "none",
          borderRadius: "3px",
          cursor: isProcessing ? "not-allowed" : "pointer",
          fontWeight: "bold"
        }}
      >
        {isProcessing ? "Processando..." : "Depositar Tokens"}
      </button>

      {status && (
        <div style={{
          marginTop: "15px",
          padding: "10px",
          backgroundColor: status.includes("❌") ? "#ffebee" : status.includes("✅") ? "#e8f5e9" : "#fff3e0",
          borderRadius: "3px",
          fontSize: "14px"
        }}>
          {status}
        </div>
      )}

      <div style={{
        marginTop: "15px",
        padding: "10px",
        backgroundColor: "#f5f5f5",
        borderRadius: "3px",
        fontSize: "12px"
      }}>
        <strong>ℹ️ Como usar:</strong>
        <ol style={{ margin: "5px 0", paddingLeft: "20px" }}>
          <li>Primeiro, crie uma campanha usando o Input acima</li>
          <li>Anote o ID da campanha retornado (use Inspect para ver)</li>
          <li>Deploy um token ERC20 de teste ou use um existente</li>
          <li>Preencha os campos e clique em "Depositar Tokens"</li>
          <li>Confirme as 2 transações no Metamask (approve + deposit)</li>
        </ol>
        <strong>Endereço do ERC20Portal:</strong> <code>{ERC20_PORTAL_ADDRESS}</code>
      </div>
    </div>
  );
};
