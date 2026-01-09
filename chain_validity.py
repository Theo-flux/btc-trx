from bitcoin_rpcpy.bitcoin_rpc import Bitcoin

Bitcoin = Bitcoin()


def get_tx_fee(tx):
    fee = 0
    total_inputs = 0
    for ins in tx["inputs"]:
        total_inputs += ins["value"]

    total_outputs = 0
    for ins in tx["outputs"]:
        total_outputs += ins["value"]

    fee = total_inputs - total_outputs
    return fee


def get_subsidy(height):
    INITIAL_SUBSIDY = 5_000_000_000
    HALVING_INTERVAL = 210_000

    halvings = height // HALVING_INTERVAL

    if halvings > 64:
        return 0

    subsidy = INITIAL_SUBSIDY >> halvings

    return subsidy


def validate_block(block):
    coinbase_output_value = block["txs"][0]["outputs"][0]["value"]
    block_subsidy = get_subsidy(block["height"])
    block_fee = 0

    for txs in block["txs"]:
        txs_inputs = txs["inputs"]
        txs_outputs = txs["outputs"]
        input_len = len(txs_inputs)
        output_len = len(txs_outputs)

        if input_len == 0:
            coinbase_output_value = txs_outputs[0]["value"]
            continue
        else:
            block_fee += get_tx_fee(txs)

    return coinbase_output_value == block_subsidy + block_fee


def showtime():
    valid_chain = []
    invalid_blocks = []

    rpc_info = Bitcoin.rpc("getinfo")
    prune_height = rpc_info["prune_height"]
    max_block_height = rpc_info["blocks"]

    start_height = 6929850

    start_blocks = Bitcoin.rpc("getblocksbyheight", start_height)

    start_block_hash = None
    for block_hash in start_blocks:
        block = Bitcoin.rpc("getblock", block_hash)
        if validate_block(block):
            start_block_hash = block_hash
            break

    if not start_block_hash:
        return {"valid": [], "invalid": []}

    valid_chains = [(start_block_hash, start_height, [start_block_hash])]
    visited_valid = {start_block_hash}
    visited_invalid = set()

    current_height = start_height

    while current_height < max_block_height and valid_chains:
        next_height = current_height + 1
        next_chains = []

        next_blocks = Bitcoin.rpc("getblocksbyheight", next_height)

        for current_hash, height, chain in valid_chains:
            for candidate_hash in next_blocks:
                if candidate_hash in visited_valid or candidate_hash in visited_invalid:
                    continue

                candidate_block = Bitcoin.rpc("getblock", candidate_hash)

                if candidate_block["prev"] == current_hash:
                    if validate_block(candidate_block):
                        visited_valid.add(candidate_hash)
                        new_chain = chain + [candidate_hash]
                        next_chains.append((candidate_hash, next_height, new_chain))
                    else:
                        visited_invalid.add(candidate_hash)
                        invalid_blocks.append(candidate_hash)

        for block_hash in next_blocks:
            if block_hash not in visited_valid and block_hash not in visited_invalid:
                block = Bitcoin.rpc("getblock", block_hash)

                parent_hash = block["prev"]
                parent_valid = parent_hash in visited_valid

                if parent_valid and validate_block(block):
                    visited_valid.add(block_hash)
                else:
                    visited_invalid.add(block_hash)
                    invalid_blocks.append(block_hash)

        if next_chains:
            valid_chains = next_chains
            current_height = next_height
        else:
            break

    if valid_chains:
        longest_chain = max(valid_chains, key=lambda x: len(x[2]))
        valid_chain = longest_chain[2]

    print(len(valid_chain), len(invalid_blocks))

    return {"valid": valid_chain, "invalid": invalid_blocks}
