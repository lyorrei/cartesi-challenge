from os import environ
import logging
import requests
import json
from eth_abi import encode

logging.basicConfig(level="INFO")
logger = logging.getLogger(__name__)

rollup_server = environ["ROLLUP_HTTP_SERVER_URL"]
logger.info(f"HTTP rollup_server url is {rollup_server}")

# Crowdfunding storage
campaigns = {}
next_campaign_id = 1

# Portal addresses
ERC20_PORTAL_ADDRESS = "0xc700D6aDd016eECd59d989C028214Eaa0fCC0051".lower()
INPUT_BOX_ADDRESS = "0xc70074BDD26d8cF983Ca6A5b89b8db52D5850051".lower()

# print(Web3.keccak(b"transfer(address,uint256)"))
ERC20_TRANSFER_FUNCTION_SELECTOR = b'\xa9\x05\x9c\xbb*\xb0\x9e\xb2\x19X?JY\xa5\xd0b:\xde4m\x96+\xcdNF\xb1\x1d\xa0G\xc9\x04\x9b'[:4]


def str2hex(string):
    """
    Encode a string as an hex string
    """
    return binary2hex(str2binary(string))


def str2binary(string):
    """
    Encode a string as an binary string
    """
    return string.encode("utf-8")


def binary2hex(binary):
    """
    Encode a binary as an hex string
    """
    return "0x" + binary.hex()


def hex2binary(hexstr):
    """
    Decodes a hex string into a regular byte string
    """
    return bytes.fromhex(hexstr[2:])


def hex2str(hexstr):
    """
    Decodes a hex string into a regular string
    """
    return hex2binary(hexstr).decode("utf-8")


def send_voucher(voucher):
    send_post("voucher", voucher)


def send_notice(notice):
    send_post("notice", notice)


def send_report(report):
    send_post("report", report)


def send_exception(exception):
    send_post("exception", exception)


def send_post(endpoint, json_data):
    response = requests.post(rollup_server + f"/{endpoint}", json=json_data)
    logger.info(
        f"/{endpoint}: Received response status {response.status_code} body {response.content}")


def handle_create_campaign(sender, payload_str):
    """
    Create a new crowdfunding campaign
    Expected input: {"action": "create", "name": "Campaign Name", "target": 1000}
    """
    global next_campaign_id

    try:
        data = json.loads(payload_str)

        # Validate input
        if "name" not in data or "target" not in data:
            raise ValueError("Missing required fields: 'name' and 'target'")

        name = data["name"]
        target = int(data["target"])

        if not name or len(name.strip()) == 0:
            raise ValueError("Campaign name cannot be empty")

        if target <= 0:
            raise ValueError("Target must be greater than 0")

        # Create campaign
        campaign_id = next_campaign_id
        campaigns[campaign_id] = {
            "id": campaign_id,
            "creator": sender,
            "name": name.strip(),
            "target": target,
            "raised": 0,
            "token_address": None,  # Will be set on first contribution
            "contributors": {},
            "status": "active"
        }

        next_campaign_id += 1

        logger.info(f"Campaign created: ID={campaign_id}, Name={name}, Target={target}, Creator={sender}")

        # Send notice
        notice_payload = str2hex(
            f"Campaign created! ID: {campaign_id}, Name: {name}, Target: {target}"
        )
        send_notice({"payload": notice_payload})

        return True

    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON: {e}")
        send_report({"payload": str2hex(f"Error: Invalid JSON format - {e}")})
        return False
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        send_report({"payload": str2hex(f"Error: {e}")})
        return False
    except Exception as e:
        logger.error(f"Error creating campaign: {e}")
        send_report({"payload": str2hex(f"Error creating campaign: {e}")})
        return False


def handle_erc20_deposit(payload):
    """
    Process ERC20 deposit from portal for crowdfunding contributions
    All deposits automatically go to campaign ID 1
    Payload format from ERC20Portal:
    - bytes 0-20: token address
    - bytes 20-40: depositor address
    - bytes 40-72: amount (uint256)
    - bytes 72+: extra data (ignored)
    """
    binary = hex2binary(payload)

    # Parse deposit data
    token_address = binary2hex(binary[:20])
    depositor = binary2hex(binary[20:40])
    amount = int.from_bytes(binary[40:72], "big")

    logger.info(f"ERC20 Deposit received:")
    logger.info(f"Token: {token_address}")
    logger.info(f"Depositor: {depositor}")
    logger.info(f"Amount: {amount}")

    if amount == 0:
        logger.info("Amount is 0, skipping")
        send_report({"payload": str2hex("Deposit amount was 0, no action taken")})
        return

    # Always contribute to campaign ID 1
    campaign_id = 1

    try:
        if campaign_id not in campaigns:
            raise ValueError(f"Campaign {campaign_id} not found. Create a campaign first!")

        campaign = campaigns[campaign_id]

        if campaign["status"] != "active":
            raise ValueError(f"Campaign {campaign_id} is not active (status: {campaign['status']})")

        # Set token address on first contribution
        if campaign["token_address"] is None:
            campaign["token_address"] = token_address
            logger.info(f"Set token address for campaign {campaign_id}: {token_address}")
        elif campaign["token_address"] != token_address:
            raise ValueError(f"Campaign {campaign_id} only accepts {campaign['token_address']}, not {token_address}")

        # Add contribution
        if depositor not in campaign["contributors"]:
            campaign["contributors"][depositor] = 0
        campaign["contributors"][depositor] += amount
        campaign["raised"] += amount

        logger.info(f"Contribution added: Campaign {campaign_id}, Amount {amount}, Total raised: {campaign['raised']}/{campaign['target']}")

        # Send notice about contribution
        notice_payload = str2hex(
            f"Contribution received: {amount} tokens to Campaign {campaign_id} ({campaign['name']}) from {depositor}"
        )
        send_notice({"payload": notice_payload})

        # Check if target reached
        if campaign["raised"] >= campaign["target"]:
            logger.info(f"Campaign {campaign_id} reached target! Creating voucher to transfer {campaign['raised']} to {campaign['creator']}")

            # Create voucher to transfer all raised funds to creator
            receiver = campaign["creator"]
            data = encode(['address', 'uint256'], [receiver, campaign["raised"]])
            voucher_payload = binary2hex(ERC20_TRANSFER_FUNCTION_SELECTOR + data)

            voucher = {
                "destination": token_address,
                "value": "0x0000000000000000000000000000000000000000000000000000000000000000",
                "payload": voucher_payload
            }

            send_voucher(voucher)

            # Mark campaign as completed
            campaign["status"] = "completed"

            # Send notice about campaign completion
            completion_notice = str2hex(
                f"Campaign {campaign_id} ({campaign['name']}) completed! Target {campaign['target']} reached. {campaign['raised']} tokens transferred to creator {campaign['creator']}"
            )
            send_notice({"payload": completion_notice})

    except ValueError as e:
        logger.error(f"Contribution validation error: {e}")
        send_report({"payload": str2hex(f"Error: {e}")})
    except Exception as e:
        logger.error(f"Error processing contribution: {e}")
        send_report({"payload": str2hex(f"Error processing contribution: {e}")})


def handle_advance(data):
    logger.info(f"Received advance request data")

    status = "accept"
    sender = data["metadata"]["msg_sender"].lower()
    payload = data["payload"]

    try:
        # Check if input came from ERC20 Portal
        if sender == ERC20_PORTAL_ADDRESS:
            logger.info("Input from ERC20 Portal - processing deposit")
            handle_erc20_deposit(payload)

        # Check if input came from InputBox (regular user input)
        else:
            logger.info(f"Input from {sender} - processing as regular input")
            try:
                # Try to decode as string
                payload_str = hex2str(payload)
                logger.info(f"Received string input: {payload_str}")

                # Try to parse as JSON to check for action
                try:
                    data_json = json.loads(payload_str)
                    action = data_json.get("action", "")

                    if action == "create":
                        # Create campaign
                        logger.info("Creating campaign")
                        handle_create_campaign(sender, payload_str)
                    else:
                        # Unknown action
                        send_report({"payload": str2hex(f"Unknown action: {action}")})
                except json.JSONDecodeError:
                    # Not JSON, just echo it as before
                    notice_payload = str2hex(f"Received input: {payload_str}")
                    send_notice({"payload": notice_payload})

            except Exception as e:
                logger.info(f"Could not decode payload as string: {e}")
                send_report(
                    {"payload": str2hex(f"Unknown input format from {sender}")})

    except Exception as e:
        status = "reject"
        msg = f"Error processing input: {e}"
        logger.error(msg)
        send_report({"payload": str2hex(msg)})

    return status


def handle_inspect(data):
    logger.info(f"Received inspect request data {data}")
    payload = data["payload"]

    try:
        # Decode payload as string
        query = hex2str(payload).strip()
        logger.info(f"Inspect query: {query}")

        # List all campaigns
        if query == "list" or query == "":
            campaigns_list = []
            for _, campaign in campaigns.items():
                campaigns_list.append({
                    "id": campaign["id"],
                    "name": campaign["name"],
                    "creator": campaign["creator"],
                    "target": campaign["target"],
                    "raised": campaign["raised"],
                    "status": campaign["status"],
                    "contributors_count": len(campaign["contributors"])
                })

            result = {
                "total_campaigns": len(campaigns),
                "campaigns": campaigns_list
            }
            response_payload = str2hex(json.dumps(result, indent=2))
            send_report({"payload": response_payload})

        # Get specific campaign details
        elif query.startswith("campaign/"):
            try:
                campaign_id = int(query.split("/")[1])
                if campaign_id not in campaigns:
                    send_report({"payload": str2hex(f"Campaign {campaign_id} not found")})
                else:
                    campaign = campaigns[campaign_id]
                    result = {
                        "id": campaign["id"],
                        "name": campaign["name"],
                        "creator": campaign["creator"],
                        "target": campaign["target"],
                        "raised": campaign["raised"],
                        "token_address": campaign["token_address"],
                        "status": campaign["status"],
                        "contributors": campaign["contributors"]
                    }
                    response_payload = str2hex(json.dumps(result, indent=2))
                    send_report({"payload": response_payload})
            except (ValueError, IndexError) as e:
                send_report({"payload": str2hex(f"Invalid query format: {query}")})

        # Unknown query
        else:
            help_text = """
Available queries:
- list or (empty): List all campaigns
- campaign/{id}: Get details of specific campaign

Examples:
- list
- campaign/1
"""
            send_report({"payload": str2hex(help_text)})

    except Exception as e:
        logger.error(f"Error processing inspect: {e}")
        send_report({"payload": str2hex(f"Error: {e}")})

    return "accept"


handlers = {
    "advance_state": handle_advance,
    "inspect_state": handle_inspect,
}

finish = {"status": "accept"}

while True:
    logger.info("Sending finish")
    response = requests.post(rollup_server + "/finish", json=finish)
    logger.info(f"Received finish status {response.status_code}")
    if response.status_code == 202:
        logger.info("No pending rollup request, trying again")
    else:
        rollup_request = response.json()
        handler = handlers[rollup_request["request_type"]]
        finish["status"] = handler(rollup_request["data"])
